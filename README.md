# 科研文献工作流 · Research Paper Workflows

一个项目级 Codex Skill，两项独立工作：**下载文献改名并上传腾讯文档**，以及 **论文精读并制作组会 PPT**。

将 `skills/research-paper-workflows/` 复制到项目根目录的 `.agents/skills/`，在该项目中调用 `$research-paper-workflows`；不需要全局安装。

- 上传：「把今天下载的论文按期刊和标题改名，上传到腾讯文档最新一期文献目录。」
- 精读：「读这篇论文，做一份可编辑的组会 PPT，重点讲证据、边界和对我项目的启发。」

上传默认用 ChatGPT/Codex 内置浏览器；首次由操作者在浏览器里登录腾讯文档。PDF 本地重命名可用 Python 标准库；压缩辅助脚本需要 Python 3 和 PyMuPDF（支持 `Document.rewrite_images()`）。浏览器上传由支持文件选择器的代理完成，并不是一个独立的腾讯文档命令行工具。仓库不含账号、共享目录 ID、论文原件或组会模板。