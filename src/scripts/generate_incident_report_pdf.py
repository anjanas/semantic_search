#!/usr/bin/env python3
"""
Generate a PDF report explaining the root cause of an ecommerce site incident.
Requires: pip install reportlab
"""

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER
import os

def create_incident_report():
    output_path = os.path.join(
        os.path.dirname(__file__), "..", "data", "operations", "ecommerce_incident_root_cause_report.pdf"
    )
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=0.75*inch,
        leftMargin=0.75*inch,
        topMargin=0.75*inch,
        bottomMargin=0.75*inch,
    )
    
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name='ReportTitle',
        parent=styles['Heading1'],
        fontSize=18,
        spaceAfter=12,
        alignment=TA_CENTER,
    ))
    styles.add(ParagraphStyle(
        name='SectionHeader',
        parent=styles['Heading2'],
        fontSize=14,
        spaceBefore=16,
        spaceAfter=8,
    ))
    styles.add(ParagraphStyle(
        name='ReportBody',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=6,
    ))
    
    story = []
    
    # Title
    story.append(Paragraph("Root Cause Analysis Report", styles['ReportTitle']))
    story.append(Paragraph("E-Commerce Platform Payment Failure Incident", styles['Heading2']))
    story.append(Spacer(1, 0.25*inch))
    
    # Executive Summary
    story.append(Paragraph("Executive Summary", styles['SectionHeader']))
    story.append(Paragraph(
        "On March 3, 2025, between 14:32 UTC and 15:47 UTC, the ecommerce platform experienced a critical "
        "outage affecting payment processing. Approximately 2,847 checkout attempts failed during this period, "
        "resulting in an estimated $89,200 in lost transactions and significant customer impact. This report "
        "documents the root cause, timeline, and corrective actions.",
        styles['ReportBody']
    ))
    story.append(Spacer(1, 0.2*inch))
    
    # Incident Timeline
    story.append(Paragraph("Incident Timeline", styles['SectionHeader']))
    timeline_data = [
        ["Time (UTC)", "Event"],
        ["14:32:15", "First payment failure detected; error rate exceeds 5% threshold"],
        ["14:32:45", "Alert triggered; on-call engineer paged"],
        ["14:35:00", "Initial assessment: Payment gateway returning 503 errors"],
        ["14:42:00", "Database connection pool exhaustion identified"],
        ["14:55:00", "Rollback of deployment v2.4.1 initiated"],
        ["15:12:00", "Connection pool limits restored; gradual recovery observed"],
        ["15:47:00", "All systems operational; incident declared resolved"],
    ]
    t = Table(timeline_data, colWidths=[1.5*inch, 4.5*inch])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472C4')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#D9E2F3')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.2*inch))
    
    # Root Cause
    story.append(Paragraph("Root Cause Analysis", styles['SectionHeader']))
    story.append(Paragraph(
        "<b>Primary Root Cause:</b> Connection pool exhaustion in the payment service's database layer.",
        styles['ReportBody']
    ))
    story.append(Paragraph(
        "The deployment v2.4.1 (released at 14:28 UTC) introduced a change to the order confirmation workflow. "
        "The new code path executed an additional database query for each transaction to fetch loyalty points "
        "balance. This query was not optimized and did not use the existing connection pool configuration.",
        styles['ReportBody']
    ))
    story.append(Paragraph(
        "Under normal load (≈50 TPS), the pool of 20 connections was sufficient. The new query added ~40ms "
        "latency per transaction, causing connections to be held longer. At 14:32, a traffic spike from a "
        "promotional email (≈120 TPS) overwhelmed the pool. New requests blocked waiting for connections, "
        "causing cascading timeouts to the payment gateway.",
        styles['ReportBody']
    ))
    story.append(Spacer(1, 0.1*inch))
    
    story.append(Paragraph("<b>Contributing Factors:</b>", styles['ReportBody']))
    factors = [
        "• Load testing did not simulate the loyalty points query under peak traffic",
        "• Connection pool metrics were not included in pre-deployment health checks",
        "• The promotional email send was not coordinated with the engineering team",
    ]
    for f in factors:
        story.append(Paragraph(f, styles['ReportBody']))
    story.append(Spacer(1, 0.2*inch))
    
    # Five Whys
    story.append(Paragraph("Five Whys Analysis", styles['SectionHeader']))
    story.append(Paragraph("1. <b>Why</b> did payments fail? — The payment service could not complete database transactions.", styles['ReportBody']))
    story.append(Paragraph("2. <b>Why</b> could it not complete transactions? — Database connections were exhausted.", styles['ReportBody']))
    story.append(Paragraph("3. <b>Why</b> were connections exhausted? — Connection hold time increased due to a new slow query.", styles['ReportBody']))
    story.append(Paragraph("4. <b>Why</b> was the new query slow? — It performed a full table scan on the loyalty_points table.", styles['ReportBody']))
    story.append(Paragraph("5. <b>Why</b> was this not caught? — The index was missing and load tests did not cover this code path.", styles['ReportBody']))
    story.append(Spacer(1, 0.2*inch))
    
    # Corrective Actions
    story.append(Paragraph("Corrective Actions", styles['SectionHeader']))
    actions_data = [
        ["Priority", "Action", "Owner", "Due Date"],
        ["P0", "Add index on loyalty_points(user_id) for the balance query", "Platform Team", "Completed"],
        ["P0", "Increase connection pool size from 20 to 50 with monitoring", "Platform Team", "Completed"],
        ["P1", "Add connection pool metrics to dashboards and alerts", "SRE", "Mar 6"],
        ["P1", "Include loyalty workflow in load test suite", "QA", "Mar 10"],
        ["P2", "Implement deployment freeze during marketing campaigns", "DevOps", "Mar 15"],
        ["P2", "Post-mortem review and runbook update", "Incident Commander", "Mar 7"],
    ]
    t2 = Table(actions_data, colWidths=[0.6*inch, 2.8*inch, 1.2*inch, 1.4*inch])
    t2.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#70AD47')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#E2EFDA')]),
    ]))
    story.append(t2)
    story.append(Spacer(1, 0.2*inch))
    
    # Lessons Learned
    story.append(Paragraph("Lessons Learned", styles['SectionHeader']))
    story.append(Paragraph(
        "• Database query performance must be validated before deployment, especially for high-frequency code paths.",
        styles['ReportBody']
    ))
    story.append(Paragraph(
        "• Connection pool sizing should account for increased latency from new features.",
        styles['ReportBody']
    ))
    story.append(Paragraph(
        "• Marketing and engineering should maintain a shared calendar for major campaigns and deployments.",
        styles['ReportBody']
    ))
    story.append(Spacer(1, 0.3*inch))
    
    # Footer
    story.append(Paragraph(
        "<i>Report generated by Incident Response Team | Confidential - Internal Use Only</i>",
        ParagraphStyle(name='Footer', parent=styles['Normal'], fontSize=8, textColor=colors.grey, alignment=TA_CENTER)
    ))
    
    doc.build(story)
    print(f"Created: {output_path}")
    return output_path


if __name__ == "__main__":
    create_incident_report()
