# AnimeLingo - 本地 AI 视频学习播放器 📺

这是一个基于 Python Flask + Google Gemini 的本地视频播放器，专为“看动漫学英语”设计。
它支持加载本地视频和字幕，并利用大模型实现**结合语境的 AI 查词**。

## ✨ 功能特点
* **本地播放**：支持 .mp4 和 .vtt 文件，无视网络卡顿。
* **AI 语境查词**：点击字幕单词，Gemini 会结合整句字幕给出精准释义（非生硬机翻）。
* **智能笔记**：自动生成例句和原句翻译。
* **隐私安全**：所有文件在本地运行，Key 直连 Google，不经过第三方服务器。

## 🚀 如何运行
1.  Clone 本仓库：
    `git clone https://github.com/你的用户名/AnimeLingo.git`
2.  安装依赖：
    `pip install -r requirements.txt`
3.  运行服务器：
    `python server.py`
4.  打开浏览器访问 `http://localhost:5000`

## 🛠 技术栈
* Backend: Python (Flask)
* AI: Google Gemini 1.5 Flash API
* Frontend: HTML5 / CSS3 / Vanilla JS
