import json
from flask import Flask, send_from_directory, request, jsonify, Response
from deep_translator import GoogleTranslator
from google import genai
from google.genai import types
import time
import os
import re

app = Flask(__name__, static_folder='.')

api_key = os.environ.get("GOOGLE_API_KEY")
if not api_key:
    api_key = input("请输入您的 Google Gemini API Key: ")

client = genai.Client(api_key=api_key)

# 1. 首页：直接返回 index.html
@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

# 2. 视频流处理：支持拖拽进度条 (Range Requests)
# Flask 的 send_from_directory 默认支持 Range，通常能解决拖拽问题
@app.route('/<path:filename>')
def serve_file(filename):
    return send_from_directory('.', filename)

# 3. 中文翻译 API接口
# 我们在本地做一个中转，前端把单词发给 Python，Python 查好发回去
@app.route('/api/translate')
def translate():
    word = request.args.get('word', '')
    context = request.args.get('context', '') 
    
    if not word:
        return jsonify({"error": "No word provided"}), 400

    # === 🛑 新增：脏数据熔断机制 ===
    # 如果上下文太长（超过 1000 字符），强制截断！
    if len(context) > 1000:
        print("⚠️ 检测到超长上下文，已自动截断！")
        context = context[:1000] + "..."

    # === 定义最大重试次数 ===
    MAX_RETRIES = 3
    
    prompt = f"""
    Target Word: "{word}"
    Context Sentence: "{context}"

    Task: 
    1. Explain the meaning of "{word}" specifically as it is used in the "Context Sentence" above.
    2. Provide the Chinese translation for that specific meaning.
    3. If the context is empty, provide the most common definition.

    Return a JSON object with exactly these keys:
    1. "en_explain": A simple English definition matching the context.
    2. "zh_meaning": The Chinese translation (concise) matching the context.
    3. "example_sentence": A NEW example sentence (do not copy the context sentence).
    4. "original_sentence": The original sentence from the context in Chinese.
    """

    # === 开始重试循环 ===
    for attempt in range(MAX_RETRIES):
        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash", 
                
                config=types.GenerateContentConfig(
                    system_instruction="You are a helpful bilingual dictionary assistant. You output strict JSON.",
                    response_mime_type="application/json",
                    
                    # 暴力关闭所有安全审查
                    safety_settings=[
                        types.SafetySetting(
                            category="HARM_CATEGORY_HARASSMENT",
                            threshold="BLOCK_NONE"
                        ),
                        types.SafetySetting(
                            category="HARM_CATEGORY_HATE_SPEECH",
                            threshold="BLOCK_NONE"
                        ),
                        types.SafetySetting(
                            category="HARM_CATEGORY_SEXUALLY_EXPLICIT",
                            threshold="BLOCK_NONE"
                        ),
                        types.SafetySetting(
                            category="HARM_CATEGORY_DANGEROUS_CONTENT",
                            threshold="BLOCK_NONE"
                        ),
                    ]
                ),
                contents=prompt
            )

            # 如果成功，直接解析并返回

            # 1. 解析 JSON
            data = json.loads(response.text)

            # === 🚑 修复代码开始：防止 Gemini 返回列表 ===
            if isinstance(data, list):
                # 如果是列表，就取第一个元素
                if len(data) > 0:
                    data = data[0]
                else:
                    data = {} # 防止空列表报错
            # === 🚑 修复代码结束 ===

            # 2. 现在 data 一定是字典了，可以放心用 .get()
            return jsonify({
                "word": word,
                "en_explain": data.get("en_explain", "No definition found."),
                "zh_meaning": data.get("zh_meaning", "暂无翻译"),
                "example_sentence": data.get("example_sentence", ""),
                "original_sentence": data.get("original_sentence", ""),
            })

        except Exception as e:
            print(f"⚠️ 第 {attempt + 1} 次请求失败: {e}")
            
            # 如果还没到最后一次，就休息一下再试
            if attempt < MAX_RETRIES - 1:
                time.sleep(1) # 休息1秒
                continue
            else:
                # === 如果3次都失败了，返回具体的错误堆栈 ===
                print("❌ 重试耗尽，放弃请求。")
                
                # 获取具体的错误文本，比如 "[SSL: UNEXPECTED_EOF_WHILE_READING]..."
                error_details = str(e)
                
                return jsonify({
                    "word": word,
                    "en_explain": "Request failed after 3 retries.", # 英文提示
                    "zh_meaning": "查询失败，具体原因见下方 👇",      # 中文提示
                    # 【关键修改】把报错原因塞进例句栏，前端不用改就能直接看到
                    "example_sentence": f"🔴 Error Details: {error_details}" ,
                    "original_sentence": ""
                }), 200

if __name__ == '__main__':
    print("🚀 服务器已启动: http://localhost:5000")
    # debug=True 方便你修改代码后自动重启
    app.run(port=5000, debug=True)