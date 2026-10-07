# 按需合并到新机PowerShell 7的当前用户profile，避免覆盖原有内容。
# 中文编码只作用于当前shell/其子进程；此片段不改PATH、代理或执行策略。
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$env:PYTHONIOENCODING = 'utf-8'
