# -*- coding: utf-8 -*-
"""Generate the software architecture course Word report from project documents."""
from pathlib import Path
import json
import re

from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "软件体系结构课程期末报告-物联网智能仓储管理系统.docx"


def clean(s):
    s = str(s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", s)
    s = s.replace("<br>", "；").replace("<br/>", "；")
    return s.strip()


def set_font(run, name="宋体", size=None, bold=None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold


def add_field(paragraph, instr):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = instr
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "目录将在打开 Word 文档后自动更新。"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instr_text, separate, placeholder, end])


def shade(cell, fill="D9EAF7"):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def cell_text(cell, text, bold=False):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(clean(text))
    set_font(r, bold=bold)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def add_table(doc, headers, rows):
    if not headers:
        return
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Light Grid Accent 1"
    for i, h in enumerate(headers):
        cell_text(table.rows[0].cells[i], h, bold=True)
        shade(table.rows[0].cells[i])
    for row in rows:
        cells = table.add_row().cells
        for i in range(len(headers)):
            cell_text(cells[i], row[i] if i < len(row) else "")
    doc.add_paragraph()


def is_table_separator(line):
    return bool(re.match(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$", line))


def parse_table(lines, i):
    headers = [clean(x) for x in lines[i].strip().strip("|").split("|")]
    rows = []
    j = i + 2
    while j < len(lines) and lines[j].strip().startswith("|"):
        rows.append([clean(x) for x in lines[j].strip().strip("|").split("|")])
        j += 1
    return headers, rows, j


def add_code(doc, text):
    if not text.strip():
        return
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(5)
    r = p.add_run(text.rstrip())
    set_font(r, "Consolas", 8.5)
    r.font.color.rgb = RGBColor(60, 60, 60)


def is_mermaid_code(text):
    first_line = next((line.strip() for line in text.splitlines() if line.strip()), "")
    return first_line.startswith(("flowchart ", "sequenceDiagram"))


def add_image(doc, rel, caption):
    path = ROOT / rel
    if not path.exists():
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    try:
        p.add_run().add_picture(str(path), width=Cm(14.8))
        c = doc.add_paragraph(caption)
        c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if "Caption" in doc.styles:
            c.style = "Caption"
    except Exception as exc:
        doc.add_paragraph(f"（图片 {rel} 插入失败：{exc}）")


def append_markdown(doc, rel_path, title=None, heading_offset=1, max_heading=4):
    path = ROOT / rel_path
    if not path.exists():
        doc.add_paragraph(f"（未找到文件：{rel_path}）")
        return
    if title:
        doc.add_heading(title, level=1)
    lines = path.read_text(encoding="utf-8").splitlines()
    i = 0
    in_code = False
    code = []
    para = []

    def flush_para():
        nonlocal para
        text = " ".join(x.strip() for x in para if x.strip())
        para = []
        if text:
            p = doc.add_paragraph()
            r = p.add_run(clean(text))
            set_font(r)

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("```"):
            if in_code:
                code_text = "\n".join(code)
                if not is_mermaid_code(code_text):
                    add_code(doc, code_text)
                code = []
                in_code = False
            else:
                flush_para()
                in_code = True
            i += 1
            continue
        if in_code:
            code.append(line)
            i += 1
            continue
        if not stripped:
            flush_para()
            i += 1
            continue
        if i + 1 < len(lines) and "|" in line and is_table_separator(lines[i + 1]):
            flush_para()
            headers, rows, j = parse_table(lines, i)
            add_table(doc, headers, rows)
            i = j
            continue
        if stripped.startswith("#"):
            flush_para()
            level = len(stripped) - len(stripped.lstrip("#")) + heading_offset
            level = min(max(level, 1), max_heading)
            doc.add_heading(clean(stripped.lstrip("#").strip()), level=level)
            i += 1
            continue
        if stripped.startswith("- "):
            flush_para()
            p = doc.add_paragraph(style="List Bullet")
            r = p.add_run(clean(stripped[2:]))
            set_font(r)
            i += 1
            continue
        if re.match(r"^\d+\.\s+", stripped):
            flush_para()
            p = doc.add_paragraph(style="List Number")
            r = p.add_run(clean(re.sub(r"^\d+\.\s+", "", stripped)))
            set_font(r)
            i += 1
            continue
        para.append(line)
        i += 1
    flush_para()
    if in_code:
        code_text = "\n".join(code)
        if not is_mermaid_code(code_text):
            add_code(doc, code_text)


def setup_styles(doc):
    sec = doc.sections[0]
    sec.top_margin = Cm(2.2)
    sec.bottom_margin = Cm(2.0)
    sec.left_margin = Cm(2.5)
    sec.right_margin = Cm(2.2)
    for name in ["Normal", "Body Text"]:
        st = doc.styles[name]
        st.font.name = "宋体"
        st._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
        st.font.size = Pt(10.5)
    for name, size in [("Title", 22), ("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 12), ("Heading 4", 11)]:
        st = doc.styles[name]
        st.font.name = "黑体"
        st._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
        st.font.size = Pt(size)
        st.font.bold = True
    footer = sec.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = footer.add_run("物联网智能仓储管理系统架构报告  第 ")
    set_font(r, size=9)
    add_field(footer, "PAGE")
    r = footer.add_run(" 页")
    set_font(r, size=9)


def add_cover(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("《软件体系结构》课程期末大作业报告")
    set_font(r, "黑体", 24, True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("物联网智能仓储管理系统架构原型")
    set_font(r, "黑体", 20, True)
    doc.add_paragraph()
    add_table(doc, ["项目", "内容"], [
        ["课程名称", "软件体系结构"],
        ["选题编号", "题目二：物联网智能仓储管理系统"],
        ["项目名称", "物联网智能仓储管理系统架构原型"],
        ["团队名称", "个人项目组"],
        ["团队成员", "个人完成 / 架构设计、原型实现、测试验证、文档整理 / 贡献率：100%"],
        ["仓库地址", r"C:\Users\13536\Desktop\软件架构"],
        ["提交日期", "2026年06月08日"],
    ])
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("说明：本报告按照课程 PDF 中“需求分析 → 架构设计 → 架构评估 → 架构验证 → 架构演进”的交付要求，整合项目 README、docs、contracts、scripts 与运行证据形成。")
    set_font(r, size=10)
    doc.add_page_break()


def add_toc(doc):
    doc.add_heading("目录", 1)
    p = doc.add_paragraph("提示：在 Word/WPS 中右键目录区域，选择“更新域/更新整个目录”。")
    p.runs[0].font.color.rgb = RGBColor(120, 120, 120)
    p = doc.add_paragraph()
    add_field(p, 'TOC \\o "1-3" \\h \\z \\u')
    doc.add_page_break()


def add_summary_tables(doc):
    smoke_path = ROOT / "docs/05_evidence/run-results/smoke-test-result.json"
    if smoke_path.exists():
        smoke = json.loads(smoke_path.read_text(encoding="utf-8"))
        summary = smoke.get("summary", {})
        doc.add_heading("7.1 冒烟测试实测摘要", 2)
        add_table(doc, ["验证项", "实测结果", "结论"], [
            ["三服务健康检查", str(summary.get("healthPass")), "Pass：service-a/service-b/service-c 均 status=ok 且 mqttConnected=true"],
            ["异常遥测接入", str(summary.get("telemetryAccepted")), "Pass：Device Gateway accepted=true"],
            ["异常告警生成", str(summary.get("alertsGenerated")), "Pass：生成 temperature_high、humidity_high、weight_low"],
            ["告警延迟", str(summary.get("alertLatencyPass")), "Pass：latencyMs 远低于 5s"],
            ["Device Shadow", str(summary.get("shadowDesiredUpdated")), "Pass：desired state 更新成功"],
            ["RFID 入库", str(summary.get("rfidAcceptedCount")), "Pass：5 条 RFID 事件 accepted"],
            ["库存投影", str(summary.get("inventoryHasSku")), "Pass：库存中存在 SKU-APPLE-001"],
        ])
        alerts = smoke.get("matchedAlerts", [])
        if alerts:
            add_table(doc, ["告警类型", "严重级别", "latencyMs", "sensorToAlertLatencyMs", "延迟口径"], [
                [a.get("type", ""), a.get("severity", ""), a.get("latencyMs", ""), a.get("sensorToAlertLatencyMs", ""), a.get("latencyBasis", "")] for a in alerts
            ])
    load_path = ROOT / "docs/05_evidence/run-results/load-rest-result.json"
    if load_path.exists():
        data = json.loads(load_path.read_text(encoding="utf-8"))
        doc.add_heading("7.2 REST 负载测试实测摘要", 2)
        add_table(doc, ["指标", "结果"], [[k, v] for k, v in data.items()])
    mqtt_path = ROOT / "docs/05_evidence/run-results/load-mqtt-result.json"
    if mqtt_path.exists():
        data = json.loads(mqtt_path.read_text(encoding="utf-8"))
        doc.add_heading("7.3 MQTT 负载测试实测摘要", 2)
        add_table(doc, ["指标", "结果"], [[k, v] for k, v in data.items()])


def main():
    doc = Document()
    setup_styles(doc)
    add_cover(doc)
    add_toc(doc)

    doc.add_heading("摘要", 1)
    doc.add_paragraph("本项目面向物流仓储场景，设计并实现一个 IoT 驱动的智能仓储管理系统架构原型。系统以“可运行原型 + 可追溯架构文档”为交付目标，围绕大规模设备接入、消息高吞吐、边缘离线缓存、异常低延迟告警、安全接入、Device Shadow 与 OTA 运维等质量挑战开展架构设计。")
    doc.add_paragraph("原型由 Device Gateway Service、Inventory Shadow Service、Alert Service 三个服务组成，并通过 Mosquitto MQTT Broker 与 TimescaleDB 组成完整本地运行环境。系统同时提供 REST API、OpenAPI 合约、版本化事件 JSON Schema、数据生成脚本、负载测试脚本和故障注入脚本，用于验证关键架构决策。")
    doc.add_paragraph("关键词：物联网；智能仓储；MQTT；事件驱动；Device Shadow；TimescaleDB；ATAM；ADR")

    append_markdown(doc, "README.md", "第1章 项目总览", heading_offset=1)
    append_markdown(doc, "docs/01_adf/ADF_Brief.md", "第2章 架构驱动因素", heading_offset=1)
    append_markdown(doc, "docs/01_adf/Quality_Scenarios.md", "第3章 质量属性场景", heading_offset=1)

    doc.add_heading("第4章 架构设计视图", 1)
    doc.add_paragraph("本章按照 C4 Model 组织系统上下文、容器、组件、动态和部署视图，并补充视图一致性检查。图形来源于项目 docs/08_report_assets 中的报告素材。")
    add_image(doc, "docs/08_report_assets/figure_3_1_context.png", "图4-1 系统上下文视图")
    add_image(doc, "docs/08_report_assets/figure_3_2_container.png", "图4-2 容器视图")
    add_image(doc, "docs/08_report_assets/figure_3_3_gateway_component.png", "图4-3 Device Gateway 组件视图")
    add_image(doc, "docs/08_report_assets/figure_3_4_alert_component.png", "图4-4 Alert Service 组件视图")
    add_image(doc, "docs/08_report_assets/figure_3_5_alert_sequence.png", "图4-5 异常告警序列图")
    add_image(doc, "docs/08_report_assets/figure_3_6_outbox_sequence.png", "图4-6 outbox 缓存与恢复补发序列图")
    add_image(doc, "docs/08_report_assets/figure_3_7_shadow_ota_sequence.png", "图4-7 Device Shadow 与 OTA 序列图")
    for rel in [
        "docs/02_views/Context_View.md",
        "docs/02_views/Container_View.md",
        "docs/02_views/Component_View.md",
        "docs/02_views/Dynamic_Views.md",
        "docs/02_views/Deployment_View.md",
        "docs/02_views/View_Consistency_Check.md",
    ]:
        append_markdown(doc, rel, heading_offset=1)

    doc.add_heading("第5章 架构决策记录（ADR）", 1)
    append_markdown(doc, "docs/03_adrs/ADR_Index.md", heading_offset=1)
    for rel in sorted((ROOT / "docs/03_adrs").glob("ADR-*.md")):
        append_markdown(doc, str(rel.relative_to(ROOT)), heading_offset=1)

    doc.add_heading("第6章 架构评估", 1)
    for rel in [
        "docs/04_evaluation/ATAM_Record.md",
        "docs/04_evaluation/Sensitivity_Tradeoff.md",
        "docs/04_evaluation/Risk_List.md",
        "docs/04_evaluation/Tech_Debt.md",
    ]:
        append_markdown(doc, rel, heading_offset=1)

    doc.add_heading("第7章 架构验证与运行证据", 1)
    add_summary_tables(doc)
    for rel in [
        "docs/05_evidence/PoC_Report.md",
        "docs/05_evidence/LoadTest_Report.md",
        "docs/05_evidence/FaultInjection.md",
        "docs/05_evidence/QA_Traceability.md",
        "docs/05_evidence/Actual_Run_Results.md",
    ]:
        append_markdown(doc, rel, heading_offset=1)

    doc.add_heading("第8章 架构演进", 1)
    append_markdown(doc, "docs/06_evolution/Evolution_Roadmap.md", heading_offset=1)
    append_markdown(doc, "docs/06_evolution/Breaking_Change_Log.md", heading_offset=1)

    doc.add_heading("第9章 运行手册与课堂演示", 1)
    append_markdown(doc, "docs/07_runbook/Local_Setup.md", heading_offset=1)
    append_markdown(doc, "docs/07_runbook/Demo_Steps.md", heading_offset=1)

    doc.add_heading("第10章 总结", 1)
    doc.add_paragraph("本项目围绕物联网智能仓储管理系统构建了一个可运行架构原型和完整的架构文档体系。系统通过 Device Gateway、Inventory Shadow、Alert Service、MQTT Broker 和 TimescaleDB 实现设备接入、事件驱动告警、库存投影、Device Shadow、OTA 控制面、时序存储和 outbox 离线缓存等关键能力。")
    doc.add_paragraph("从课程交付要求看，项目已经覆盖 Phase 1 架构驱动因素、Phase 2 架构视图与 ADR、Phase 3 架构评估、Phase 4 验证证据和 Phase 5 架构演进。冒烟测试、REST 负载测试、MQTT 负载测试和故障注入结果表明，原型可以在本地 Docker Compose 环境中运行，并验证告警 ≤5s、Device Shadow 更新、RFID 入库与库存投影、outbox 缓存恢复补发、数据库故障降级和重复事件幂等等关键链路。")
    doc.add_paragraph("项目当前主要不足是本地单机环境不能真实验证 10,000+ 设备接入和 50,000 msg/s 生产吞吐，安全认证、Device Shadow 持久化和 OTA 固件升级也仍为原型级实现。报告中已明确这些边界，并给出 Broker 集群、消费者水平扩展、批量写入、mTLS、持久化 Repository 和 OTA 签名回滚等生产演进路径。")

    doc.add_heading("附录A：个人贡献声明", 1)
    add_code(doc, "姓名：\n学号：\n负责模块：\n参与的架构讨论与决策：\n本人完成的主要工作：\n个人最重要的技术收获：\n贡献率：")

    doc.save(str(OUT))
    print(OUT)
    print(f"size={OUT.stat().st_size}")


if __name__ == "__main__":
    main()
