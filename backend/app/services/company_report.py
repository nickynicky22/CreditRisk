"""LOT 3C — rapport PDF distinct pour les personnes morales.

Le rapport des particuliers reste la vue HTML imprimable du LOT 2. Ce module
produit un PDF natif, avec les ratios par exercice, les règles, les alertes, les
données manquantes et les deux validations. Aucun score unique n'y figure.
"""
from __future__ import annotations

from decimal import Decimal
from io import BytesIO
from xml.sax.saxutils import escape as _xml_escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

CHARCOAL = colors.HexColor("#1f2933")
MINERAL = colors.HexColor("#6b7280")
LINE = colors.HexColor("#d1d5db")
PAPER = colors.HexColor("#f7f5f0")
TERRACOTTA = colors.HexColor("#b45309")
GREEN = colors.HexColor("#15803d")

STATUS_LABELS = {
    "calcule": "calculé",
    "partiel": "partiel",
    "non_calculable": "non calculable",
    "satisfaite": "satisfaite",
    "non_satisfaite": "non satisfaite",
    "non_evaluable": "non évaluable",
    "conforme": "conforme",
    "avertissement": "avertissement",
    "non_conforme": "non conforme",
    "approved": "approuvé",
    "approved_with_conditions": "approuvé avec conditions",
    "declined": "refusé",
    "pending_second_validation": "seconde validation attendue",
}

RATIO_ORDER = (
    "dscr",
    "net_debt_to_ebitda",
    "equity_to_total_assets",
    "working_capital_days",
    "revenue_growth",
    "operating_margin",
    "current_ratio",
    "client_concentration",
)

SEVERITY_LABELS = {
    "critique": "Critique",
    "avertissement": "Vigilance",
    "information": "Information",
}


def escape(value) -> str:
    """Échappe le XML et normalise les caractères hors WinAnsi.

    Les polices standard ReportLab (Helvetica) ne couvrent pas le signe moins
    typographique ni les apostrophes courbes : sans cette normalisation, ils
    apparaissent comme des carrés noirs dans le PDF.
    """
    text = str(value)
    for source, target in (
        ("\u2212", "-"), ("\u2019", "'"), ("\u2018", "'"),
        ("\u201c", '"'), ("\u201d", '"'), ("\u0153", "oe"), ("\u0152", "OE"),
    ):
        text = text.replace(source, target)
    return _xml_escape(text)


def _fmt_amount(value) -> str:
    if value is None:
        return "—"
    try:
        number = Decimal(str(value))
    except Exception:
        return str(value)
    return f"{number:,.0f} FCFA".replace(",", " ")


def _fmt_value(value: str | None, unit: str | None) -> str:
    if value is None:
        return "—"
    suffix = {"pourcent": " %", "jours": " j", "mois": " mois"}.get(unit or "", "")
    return f"{value}{suffix}"


def _footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MINERAL)
    canvas.drawString(18 * mm, 12 * mm, "Rapport d'entreprise — CreditRisk AI")
    canvas.drawRightString(192 * mm, 12 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build_company_report(
    *,
    application,
    customer,
    analysis: dict,
    validations: list[dict],
    generated_by: str,
) -> bytes:
    """Construit le PDF et renvoie ses octets."""
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title=f"Rapport d'entreprise — dossier {application.id}",
        author="CreditRisk AI",
    )

    base = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CompanyTitle", parent=base["Title"], fontName="Helvetica-Bold",
        fontSize=19, leading=23, textColor=CHARCOAL, alignment=0, spaceAfter=2,
    )
    subtitle_style = ParagraphStyle(
        "CompanySubtitle", parent=base["Normal"], fontName="Helvetica",
        fontSize=9, leading=13, textColor=MINERAL, spaceAfter=12,
    )
    heading_style = ParagraphStyle(
        "CompanyHeading", parent=base["Heading2"], fontName="Helvetica-Bold",
        fontSize=12, leading=15, textColor=CHARCOAL, spaceBefore=12, spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "CompanyBody", parent=base["Normal"], fontName="Helvetica",
        fontSize=9, leading=13, textColor=CHARCOAL,
    )
    small_style = ParagraphStyle(
        "CompanySmall", parent=body_style, fontSize=8, leading=11, textColor=MINERAL,
    )
    cell_style = ParagraphStyle(
        "CompanyCell", parent=body_style, fontSize=8, leading=10,
    )
    cell_muted = ParagraphStyle(
        "CompanyCellMuted", parent=cell_style, textColor=MINERAL,
    )
    cell_right = ParagraphStyle(
        "CompanyCellRight", parent=cell_style, alignment=2,
    )

    elements: list = []

    company_name = customer.company_name or analysis.get("company_name") or "Entreprise"
    elements.append(Paragraph("Rapport d'analyse — personne morale", title_style))
    elements.append(Paragraph(
        f"{escape(company_name)} · dossier {escape(str(application.id)[:8])} · "
        f"édité par {escape(generated_by)} le {escape(analysis.get('analysis_date', ''))}",
        subtitle_style,
    ))

    info_rows = [
        ["Entreprise", company_name],
        ["Numéro client", getattr(customer, "customer_number", "—") or "—"],
        ["Montant demandé", _fmt_amount(application.requested_amount_fcfa)],
        ["Durée", f"{application.duration_months} mois"],
        ["Taux nominal", f"{application.proposed_rate_percent} %"],
        ["Statut du dossier", application.status],
        ["Référentiel", analysis.get("referential", {}).get("code", "—")],
    ]
    info_table = Table(
        [[Paragraph(escape(str(label)), cell_muted),
          Paragraph(escape(str(value)), cell_style)] for label, value in info_rows],
        colWidths=[45 * mm, 129 * mm],
    )
    info_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), PAPER),
        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    elements.append(info_table)

    notice = analysis.get("score_notice")
    if notice:
        elements.append(Spacer(1, 8))
        elements.append(Paragraph(escape(notice), small_style))

    # ------------------------------------------------------------------
    # Ratios par exercice
    # ------------------------------------------------------------------
    elements.append(Paragraph("Ratios par exercice", heading_style))
    exercises = analysis.get("exercises") or []
    if exercises:
        years = [str(exercise.get("fiscal_year")) for exercise in exercises]
        header = ["Ratio", *years]
        ratio_rows: list[list] = [[
            Paragraph("Ratio", ParagraphStyle("th", parent=cell_style, fontName="Helvetica-Bold", textColor=colors.white)),
            *[
                Paragraph(year, ParagraphStyle("thy", parent=cell_right, fontName="Helvetica-Bold", textColor=colors.white))
                for year in years
            ],
        ]]
        for key in RATIO_ORDER:
            definition = (analysis.get("ratios") or {}).get(key, {})
            label = definition.get("label", key)
            unit = definition.get("unit")
            row = [Paragraph(escape(label), cell_style)]
            for exercise in exercises:
                entry = (exercise.get("ratios") or {}).get(key, {})
                value = _fmt_value(entry.get("value"), unit)
                status = STATUS_LABELS.get(entry.get("status"), entry.get("status") or "")
                row.append(Paragraph(
                    f"{escape(value)}<br/><font size='7' color='#6b7280'>{escape(status)}</font>",
                    cell_right,
                ))
            ratio_rows.append(row)
        ratio_table = Table(ratio_rows, colWidths=[64 * mm, 36 * mm, 36 * mm, 36 * mm][: 1 + len(years)], repeatRows=1)
        ratio_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), CHARCOAL),
            ("BOX", (0, 0), (-1, -1), 0.5, LINE),
            ("INNERGRID", (0, 0), (-1, -1), 0.25, LINE),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PAPER]),
        ]))
        elements.append(ratio_table)
        elements.append(Spacer(1, 3))
        elements.append(Paragraph(
            "Le DSCR par exercice rapporte l'EBE de l'exercice à l'annuité totale du "
            "dossier (engagements en cours + nouvelle demande) : il est indicatif et "
            "ne reconstitue pas l'annuité historique de chaque exercice.",
            small_style,
        ))
    else:
        elements.append(Paragraph("Aucun exercice financier enregistré.", body_style))

    # ------------------------------------------------------------------
    # Règles
    # ------------------------------------------------------------------
    elements.append(Paragraph("Règles du référentiel", heading_style))
    rules = analysis.get("rules") or []
    if rules:
        rule_rows = [[
            Paragraph("Règle", ParagraphStyle("rh", parent=cell_style, fontName="Helvetica-Bold", textColor=colors.white)),
            Paragraph("Seuil", ParagraphStyle("rh2", parent=cell_style, fontName="Helvetica-Bold", textColor=colors.white)),
            Paragraph("Valeur", ParagraphStyle("rh3", parent=cell_right, fontName="Helvetica-Bold", textColor=colors.white)),
            Paragraph("Statut", ParagraphStyle("rh4", parent=cell_style, fontName="Helvetica-Bold", textColor=colors.white)),
        ]]
        for rule in rules:
            rule_rows.append([
                Paragraph(escape(str(rule.get("label", rule.get("code", "")))), cell_style),
                Paragraph(escape(f"{rule.get('operator', '')} {rule.get('threshold', '')} {rule.get('unit', '')}"), cell_style),
                Paragraph(escape(_fmt_value(rule.get("value"), rule.get("unit"))), cell_right),
                Paragraph(escape(STATUS_LABELS.get(rule.get("status"), rule.get("status") or "")), cell_style),
            ])
        rules_table = Table(rule_rows, colWidths=[80 * mm, 30 * mm, 34 * mm, 30 * mm], repeatRows=1)
        rules_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), CHARCOAL),
            ("BOX", (0, 0), (-1, -1), 0.5, LINE),
            ("INNERGRID", (0, 0), (-1, -1), 0.25, LINE),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PAPER]),
        ]))
        elements.append(rules_table)
    else:
        elements.append(Paragraph("Aucune règle évaluable.", body_style))

    # ------------------------------------------------------------------
    # Alertes
    # ------------------------------------------------------------------
    alerts = analysis.get("alerts") or []
    elements.append(Paragraph("Alertes", heading_style))
    if alerts:
        for alert in alerts:
            label = SEVERITY_LABELS.get(alert.get("severity"), alert.get("severity", ""))
            color = "#b45309" if alert.get("severity") == "critique" else "#1f2933"
            elements.append(Paragraph(
                f"<font color='{color}'><b>{escape(str(label))}</b></font> — "
                f"{escape(str(alert.get('message', '')))}",
                body_style,
            ))
            elements.append(Spacer(1, 2))
    else:
        elements.append(Paragraph("Aucune alerte.", body_style))

    # ------------------------------------------------------------------
    # Données manquantes
    # ------------------------------------------------------------------
    missing = analysis.get("missing_data") or []
    elements.append(Paragraph("Données manquantes", heading_style))
    if missing:
        for item in missing:
            elements.append(Paragraph(
                f"• {escape(str(item.get('label', item.get('code', ''))))} — "
                f"{escape(str(item.get('impact', '')))}",
                body_style,
            ))
    else:
        elements.append(Paragraph("Aucune donnée requise n'est manquante.", body_style))

    # ------------------------------------------------------------------
    # Validations
    # ------------------------------------------------------------------
    elements.append(Paragraph("Double validation", heading_style))
    elements.append(Paragraph(
        "Tout dossier d'entreprise exige deux validations distinctes avant sa décision.",
        body_style,
    ))
    if validations:
        validation_rows = [[
            Paragraph("Rang", ParagraphStyle("vh", parent=cell_style, fontName="Helvetica-Bold", textColor=colors.white)),
            Paragraph("Validateur", ParagraphStyle("vh2", parent=cell_style, fontName="Helvetica-Bold", textColor=colors.white)),
            Paragraph("Avis", ParagraphStyle("vh3", parent=cell_style, fontName="Helvetica-Bold", textColor=colors.white)),
            Paragraph("Justification", ParagraphStyle("vh4", parent=cell_style, fontName="Helvetica-Bold", textColor=colors.white)),
        ]]
        for validation in validations:
            validation_rows.append([
                Paragraph(str(validation.get("validation_rank", "—")), cell_style),
                Paragraph(escape(str(validation.get("validator_name", "—"))), cell_style),
                Paragraph(escape(STATUS_LABELS.get(validation.get("decision"), validation.get("decision") or "")), cell_style),
                Paragraph(escape(str(validation.get("justification", ""))), cell_style),
            ])
        validations_table = Table(validation_rows, colWidths=[14 * mm, 42 * mm, 38 * mm, 80 * mm], repeatRows=1)
        validations_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), CHARCOAL),
            ("BOX", (0, 0), (-1, -1), 0.5, LINE),
            ("INNERGRID", (0, 0), (-1, -1), 0.25, LINE),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        elements.append(validations_table)
    else:
        elements.append(Paragraph("Aucune validation enregistrée à ce jour.", body_style))

    # ------------------------------------------------------------------
    # Limites
    # ------------------------------------------------------------------
    limits = analysis.get("limits") or []
    if limits:
        elements.append(Paragraph("Limites de l'analyse", heading_style))
        for limit in limits:
            elements.append(Paragraph(f"• {escape(str(limit))}", small_style))

    elements.append(Spacer(1, 10))
    elements.append(Paragraph(
        "Document généré par CreditRisk AI. Aucun score unique ni probabilité de défaut "
        "n'est calculé pour une personne morale : les ratios et règles sont présentés "
        "séparément et la décision reste humaine.",
        small_style,
    ))

    document.build(elements, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()
