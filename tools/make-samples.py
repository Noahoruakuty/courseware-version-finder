#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 samples/ 下 4 份自制 .docx 样例（AP 统计 TPS 第三章）。

只依赖标准库：手写最小 OOXML 包，带真实 Word 页眉。
不联网、不读取任何真实文件。全部内容为自编假数据。
"""

import os
import zipfile
from datetime import datetime
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(os.path.dirname(HERE), "samples")

# 固定 zip 条目时间，保证内容相同则字节相同（git 里不会每次重生成都显示改动）
FIXED_ZIP_TIME = (2026, 12, 5, 9, 0, 0)

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
R = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/>
</Types>"""

ROOT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""

DOC_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" Target="header1.xml"/>
</Relationships>"""


def run(text, bold=False, size=22, color=None, italic=False, east="宋体", ascii_font="Arial"):
    rpr = [f'<w:rFonts w:ascii="{ascii_font}" w:hAnsi="{ascii_font}" w:eastAsia="{east}"/>']
    if bold:
        rpr.append("<w:b/>")
    if italic:
        rpr.append("<w:i/>")
    if color:
        rpr.append(f'<w:color w:val="{color}"/>')
    rpr.append(f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>')
    return f'<w:r><w:rPr>{"".join(rpr)}</w:rPr><w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def para(text, kind="p"):
    if kind == "t":          # 大标题
        ppr = '<w:pPr><w:spacing w:before="0" w:after="80"/><w:jc w:val="center"/></w:pPr>'
        return f"<w:p>{ppr}{run(text, bold=True, size=34, east='黑体')}</w:p>"
    if kind == "s":          # 副标题
        ppr = '<w:pPr><w:spacing w:before="0" w:after="160"/><w:jc w:val="center"/></w:pPr>'
        return f"<w:p>{ppr}{run(text, size=20, color='595959', italic=True)}</w:p>"
    if kind == "h":          # 小节标题
        ppr = '<w:pPr><w:spacing w:before="240" w:after="80"/></w:pPr>'
        return f"<w:p>{ppr}{run(text, bold=True, size=26, east='黑体')}</w:p>"
    if kind == "b":          # 项目符号
        ppr = ('<w:pPr><w:spacing w:before="0" w:after="40"/>'
               '<w:ind w:left="420" w:hanging="220"/></w:pPr>')
        return f"<w:p>{ppr}{run('• ' + text)}</w:p>"
    if kind == "note":       # 页眉同款的学期行（正文首行，便于抽取）
        ppr = ('<w:pPr><w:spacing w:before="0" w:after="240"/>'
               '<w:pBdr><w:bottom w:val="single" w:sz="6" w:space="4" w:color="999999"/></w:pBdr></w:pPr>')
        return f"<w:p>{ppr}{run(text, size=18, color='595959')}</w:p>"
    ppr = '<w:pPr><w:spacing w:before="0" w:after="80"/></w:pPr>'
    return f"<w:p>{ppr}{run(text)}</w:p>"


def header_xml(text):
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            f'<w:hdr {W} {R}><w:p><w:pPr><w:jc w:val="right"/>'
            f'<w:pBdr><w:bottom w:val="single" w:sz="6" w:space="2" w:color="999999"/></w:pBdr>'
            f'</w:pPr>{run(text, size=16, color="595959")}</w:p></w:hdr>')


def document_xml(blocks):
    body = "".join(para(t, k) for k, t in blocks)
    sect = ('<w:sectPr><w:headerReference w:type="default" r:id="rId1"/>'
            '<w:pgSz w:w="11906" w:h="16838"/>'
            '<w:pgMar w:top="1247" w:right="1247" w:bottom="1247" w:left="1247" '
            'w:header="567" w:footer="567" w:gutter="0"/></w:sectPr>')
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            f'<w:document {W} {R}><w:body>{body}{sect}</w:body></w:document>')


def _write(z, name, data):
    """固定 zip 条目时间戳，保证同一份内容每次生成字节一致，不弄脏 git。"""
    info = zipfile.ZipInfo(name, date_time=FIXED_ZIP_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o600 << 16
    z.writestr(info, data)


def build(path, header_text, blocks):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        _write(z, "[Content_Types].xml", CONTENT_TYPES)
        _write(z, "_rels/.rels", ROOT_RELS)
        _write(z, "word/_rels/document.xml.rels", DOC_RELS)
        _write(z, "word/document.xml", document_xml(blocks))
        _write(z, "word/header1.xml", header_xml(header_text))


# ---------------------------------------------------------------- 样例内容

CURRENT = [
    ("note", "2026 秋季学期　｜　AP 统计（TPS）　｜　第三章 描述关系"),
    ("t", "AP 统计（TPS）第三章　描述关系　学案"),
    ("s", "2026 秋季学期　修订版　Rev. 2026-11"),
    ("h", "学习目标"),
    ("b", "用散点图与相关系数描述两个定量变量之间的关系。"),
    ("b", "求最小二乘回归线，并用残差与 r² 评价拟合效果。"),
    ("h", "3.1 散点图与相关系数（Scatterplots and Correlation）"),
    ("p", "把成对的定量数据画在平面上：一个变量作横轴（解释变量 x），另一个作纵轴（响应变量 y）。"),
    ("p", "描述关系时回答四件事：方向（正 / 负）、形式（线性 / 非线性）、强度（强 / 弱）、有无离群点或高杠杆点。"),
    ("p", "散点图只能显示相关关系，不能仅凭图形断言因果关系。"),
    ("p", "相关系数 r 度量两个定量变量之间线性关联的方向与强度，取值范围满足 −1 ≤ r ≤ 1。"),
    ("p", "性质：r 无量纲，不随 x、y 的单位改变；交换 x 与 y，r 不变；r 只反映线性关系，曲线关系即使很强，r 也可能接近 0；r 对离群点敏感。"),
    ("p", "计算式（本版修订）：r = 1/(n−1) · Σ[ (xᵢ−x̄)/sₓ ] · [ (yᵢ−ȳ)/s_y ]，其中 sₓ、s_y 为样本标准差。"),
    ("h", "3.2 最小二乘回归线（Least-Squares Regression）"),
    ("p", "回归线写作 ŷ = a + bx，其中斜率 b = r · (s_y / sₓ)，截距 a = ȳ − b·x̄。"),
    ("p", "最小二乘的含义：使残差平方和 Σ(yᵢ − ŷᵢ)² 达到最小。"),
    ("p", "残差 = 观测值 − 预测值。用残差图检查线性是否合适：残差应无规律地散布在 0 附近，若呈弯曲趋势说明线性模型不合适。"),
    ("p", "r² 表示 y 的变异中可被回归线解释的比例。"),
    ("p", "回归线一定经过点 (x̄, ȳ)，但不一定过原点。"),
    ("h", "课堂练习"),
    ("p", "1. 给出 8 组 (x, y) 数据，画散点图并描述方向、形式、强度。"),
    ("p", "2. 计算 r，判断是否为强线性关系。"),
    ("p", "3. 写出回归方程，并解释斜率 b 的实际含义。"),
    ("p", "4. 某点残差为 −2.4，说明该点相对回归线偏高还是偏低。"),
    ("h", "修订说明"),
    ("p", "本版为 2026 秋季修订版：r 的计算改用样本标准差的标准化形式；新增用残差图判断线性的内容；删除 2025 版中「回归线必过原点」的错误表述。"),
]

OLD_DRAFT = [
    ("note", "2025 秋季学期　｜　AP 统计（TPS）　｜　第三章 描述关系"),
    ("t", "AP 统计（TPS）第三章　描述关系　学案"),
    ("s", "2025 秋季学期　第一稿　未修订"),
    ("h", "学习目标"),
    ("b", "认识散点图，会用相关系数 r 描述线性关系。"),
    ("h", "3.1 散点图与相关系数"),
    ("p", "把成对数据画在平面上，观察方向与强弱。"),
    ("p", "r 在 −1 到 1 之间，越接近 ±1，线性关系越强。"),
    ("p", "计算：r = Σ(xᵢ−x̄)(yᵢ−ȳ) / (n · σₓ · σ_y)。（本稿写法，待核）"),
    ("h", "3.2 回归线"),
    ("p", "回归线是拟合数据的一条直线，一般过原点。"),
    ("h", "待办"),
    ("p", "残差部分未写；课堂练习未配；r² 未涉及。"),
]

ANSWER_KEY = [
    ("note", "2026 秋季学期　｜　AP 统计（TPS）　｜　第三章 ｜ 教师用 · 含解答"),
    ("t", "AP 统计（TPS）第三章　描述关系　学案（含答案）"),
    ("s", "教师用卷　含完整解答　请勿下发学生"),
    ("h", "练习 1 解答"),
    ("p", "散点图整体呈左下—右上分布：方向为正，形式近似线性，无明显离群点，强度较强。"),
    ("h", "练习 2 解答"),
    ("p", "由 8 组数据算得 r ≈ 0.86，属强正线性相关。"),
    ("h", "练习 3 解答"),
    ("p", "b = r · s_y / sₓ = 0.86 × 1.9 / 1.2 ≈ 1.36，a = ȳ − b·x̄ ≈ 4.2。"),
    ("p", "回归方程 ŷ ≈ 4.2 + 1.36x。斜率含义：x 每增加 1 个单位，y 平均增加约 1.36 个单位。"),
    ("h", "练习 4 解答"),
    ("p", "残差为负，说明观测值低于回归线的预测值，该点位于回归线下方。"),
    ("h", "本卷覆盖范围"),
    ("p", "散点图、相关系数 r、最小二乘回归线、残差与 r²。"),
]

DISTRACTOR = [
    ("note", "2026 秋季学期　｜　AP 统计（TPS）　｜　第二章 建模数据分布"),
    ("t", "AP 统计（TPS）第二章　2.2 节　密度曲线与正态分布　复习学案"),
    ("s", "2026 秋季学期　第三章开课前复习用"),
    ("h", "2.2 密度曲线（Density Curves）"),
    ("p", "密度曲线下的总面积等于 1，曲线与横轴之间某段区间的面积，就是观测落在此区间的比例。"),
    ("p", "密度曲线可以看作平滑后的直方图，纵轴是密度而不是频数。"),
    ("h", "2.2 正态分布（Normal Distributions）"),
    ("p", "正态曲线由均值 μ 与标准差 σ 唯一确定，关于 x = μ 对称，在 μ 处最高。"),
    ("p", "68–95–99.7 规则：约 68% 的观测落在 μ ± σ 内，约 95% 落在 μ ± 2σ 内，约 99.7% 落在 μ ± 3σ 内。"),
    ("h", "2.2 标准正态与 z 分数"),
    ("p", "z = (x − μ) / σ，表示该观测值偏离均值多少个标准差；标准正态分布为 N(0, 1)。"),
    ("p", "用标准正态表求比例，或用正态概率图判断数据是否近似正态。"),
    ("h", "说明"),
    ("p", "本节属第二章内容，供第三章开课前复习使用，不涉及散点图与回归。"),
]

FILES = [
    ("AP统计_TPS_第三章_学案.docx", "2026 秋季学期 ｜ AP 统计（TPS）｜ 第三章 描述关系", CURRENT,
     datetime(2026, 11, 12, 9, 15)),
    ("AP_Stats_Ch3_学案_最终版.docx", "2025 秋季学期 ｜ AP 统计（TPS）｜ 第三章 描述关系", OLD_DRAFT,
     datetime(2025, 9, 20, 10, 0)),
    ("AP统计_TPS_第三章_学案（含答案）.docx", "2026 秋季学期 ｜ AP 统计（TPS）｜ 第三章 ｜ 教师用 · 含解答", ANSWER_KEY,
     datetime(2026, 12, 4, 21, 40)),
    ("AP统计_TPS_2.2节复习_第三章前测_学案.docx", "2026 秋季学期 ｜ AP 统计（TPS）｜ 第二章 建模数据分布", DISTRACTOR,
     datetime(2026, 10, 8, 15, 30)),
]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for name, hdr, blocks, mtime in FILES:
        path = os.path.join(OUT_DIR, name)
        build(path, hdr, blocks)
        ts = mtime.timestamp()
        os.utime(path, (ts, ts))
        print(f"OK  {name}  mtime={mtime:%Y-%m-%d %H:%M}  {os.path.getsize(path)}B")


if __name__ == "__main__":
    main()
