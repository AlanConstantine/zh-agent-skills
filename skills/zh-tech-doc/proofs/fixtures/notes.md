# 结构检查的验收测试

断言的是「检查器真的能看出结构问题」，并且好文档不会被误伤。

## 检查项

| 规则 | 严重度 | 说明 |
|---|---|---|
| missing-h1 / multiple-h1 / h1-not-first | error / warn | 一个文档一个 H1，且在开头 |
| skipped-heading-level | warn | H2 不能直接跳到 H4 |
| fence-without-language | warn | 代码块必须标语言 |
| empty-section | error | 空章节要让读者以为内容丢了 |
| broken-link | error | 相对链接必须指向存在的文件 |
