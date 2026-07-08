---
name: powershell-markdown-escaping-lessons
description: PowerShell 写 Markdown 时反引号与文件句柄相关踩坑
metadata:
  type: lesson
  created: 2026-06-17
  bridge: true
---

# PowerShell 写 Markdown 踩坑

## 现象

在 PowerShell 双引号字符串中写 Markdown 反引号字段名，如 `` `fstatus` ``、`` `vip_order` `` 时，反引号会被解释为转义字符，导致字段名变成控制字符；读写同一文件时还曾因文件句柄占用导致 README 被截空。

## 根因

PowerShell 的反引号是转义符，不是普通字符。用双引号 here-string 或普通字符串生成 Markdown 时，反引号字段名会被解释；同一 pipeline 中读写同一路径也可能触发句柄冲突。

## 修正方式

- 写 Markdown 大段内容优先使用单引号 here-string `@' ... '@`。
- 需要动态拼接含反引号的字段表时，用 `StringBuilder` 并显式双写反引号。
- 读写同一文件时分离读写步骤，必要时使用 `[System.IO.File]::ReadAllText/WriteAllText`。
- 写完后立即 `Get-Content -Encoding UTF8 -TotalCount` 抽查关键段落。

## 防范

以后在 Windows PowerShell 中生成 Markdown，不要用双引号字符串直接包反引号字段名；大批文档重写前先验证前 30 行和关键表格。
