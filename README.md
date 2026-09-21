# 最小 EPUB 3 学习样例

这是一本“尽量小、但关键关系完整”的 EPUB 3。`minimal-learning.epub` 是最终成品，其余目录和文件是它解压后的源码及构建工具。

## 目录结构

```text
minimal-epub-tutorial/
├── minimal-learning.epub
├── build_epub.py
├── README.md
├── mimetype
├── META-INF/
│   └── container.xml
└── EPUB/
    ├── package.opf
    ├── nav.xhtml
    ├── chapter.xhtml
    └── styles/
        └── style.css
```

## 文件分别做什么

| 文件                     | 作用                                                        | 谁引用它                              |
| ------------------------ | ----------------------------------------------------------- | ------------------------------------- |
| `mimetype`               | 声明这个 ZIP 是 EPUB；内容必须精确为 `application/epub+zip` | ZIP/阅读器直接识别                    |
| `META-INF/container.xml` | 告诉阅读器包文档位于哪里                                    | 指向 `EPUB/package.opf`               |
| `EPUB/package.opf`       | 全书总清单：书名、语言、标识符、资源和阅读顺序              | `manifest` 登记资源，`spine` 排列正文 |
| `EPUB/nav.xhtml`         | 给读者看的目录                                              | 链接到 `chapter.xhtml`                |
| `EPUB/chapter.xhtml`     | 实际正文                                                    | 引用 `styles/style.css`               |
| `EPUB/styles/style.css`  | 控制正文外观；不是 EPUB 最低合规必需文件                    | 被 `chapter.xhtml` 引用               |

## 关系链

```text
阅读器
  ├─读取→ mimetype
  └─读取→ META-INF/container.xml
              └─定位→ EPUB/package.opf
                           ├─manifest 登记→ nav.xhtml、chapter.xhtml、style.css
                           └─spine 排序→ chapter.xhtml
                                  └─引用→ styles/style.css
nav.xhtml ──目录链接→ chapter.xhtml
```

关键区别：`manifest` 回答“包里有哪些出版物资源”，`spine` 回答“正文按什么顺序阅读”。资源在 ZIP 中存在，并不代表它自动进入阅读顺序。

## `spine` 如何找到正文文件

`spine` 中的 `itemref` 不直接保存文件路径。它的 `idref` 先引用 `manifest` 中某个 `item` 的 `id`，再通过该 `item` 的 `href` 定位实际文件：

```text
spine/itemref@idref
  → manifest/item@id
  → manifest/item@href
  → 实际文件
```

当前示例中的对应关系是：

```xml
<manifest>
  <item id="chapter" href="chapter.xhtml" media-type="application/xhtml+xml"/>
</manifest>
<spine>
  <itemref idref="chapter"/>
</spine>
```

解析过程如下：

1. `idref="chapter"` 在同一个 `package.opf` 的 `manifest` 中查找 `id="chapter"`。
2. 找到该清单项后读取 `href="chapter.xhtml"`。
3. `href` 相对于 `package.opf` 所在目录解析。当前包文档位于 `EPUB/package.opf`，所以实际文件是 `EPUB/chapter.xhtml`。

“相对于 `EPUB` 目录”只适用于当前目录布局；准确规则始终是“相对于 `package.opf` 所在目录”。例如 `href="text/chapter01.xhtml"` 在当前结构中会指向 `EPUB/text/chapter01.xhtml`。

## 为什么 ZIP 不能随便压

EPUB 是 ZIP 容器，但有两条特殊规则：

1. `mimetype` 必须是 ZIP 中的第一项。
2. `mimetype` 必须不压缩，内容不能带 BOM、空格或换行。
   因此不要直接在文件管理器里把整个目录随手压缩并改后缀。

## 构建

在 PowerShell 中执行：

```powershell
python .\build_epub.py
```

生成文件为 `minimal-learning.epub`。脚本会检查必需源文件、XML/XHTML 语法、`mimetype` 内容，以及它在 ZIP 中的位置和压缩方式。

## 自己动手观察

1. 把 `minimal-learning.epub` 复制一份并改名为 `.zip`，解压观察结构。
2. 修改 `chapter.xhtml` 的段落，再重新构建，观察正文变化。
3. 修改 `style.css` 的颜色，再重新构建，观察样式变化。
4. 在 `package.opf` 的 `manifest` 中删除 CSS 项再用 EPUBCheck 检查，观察“文件存在但未登记”的错误。
5. 新增第二章时，把它加入 `manifest`，再把对应 `itemref` 加入 `spine`，最后在 `nav.xhtml` 中添加目录链接。

## 使用 EPUBCheck 做标准校验

本机安装 EPUBCheck 后执行：

```powershell
java -jar epubcheck.jar .\minimal-learning.epub
```

期望结果是没有 error 或 warning。当前构建脚本只做教学样例所需的关键结构校验，不能代替完整 EPUBCheck。
