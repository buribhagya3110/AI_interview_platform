"""
modules/pdf_module.py
Replacement template.

NOTE:
This is a simplified, robust PDF generator using fpdf2 that avoids
Unicode and horizontal-space errors by sanitizing and wrapping text.
"""

import os
from datetime import datetime
from fpdf import FPDF
from config import ActiveConfig


def clean_text(text):
    if text is None:
        return ""
    text = str(text)
    repl = {
        "—":"-","–":"-","…":"...","✓":"[OK]","✔":"[OK]","✗":"[X]",
        "→":"->","•":"*","★":"*","“":'"',"”":'"',"‘":"'", "’":"'"
    }
    for a,b in repl.items():
        text=text.replace(a,b)
    return text.encode("latin-1","replace").decode("latin-1")


class InterviewPDF(FPDF):
    def header(self):
        self.set_font("Helvetica","B",16)
        self.cell(0,10,"AI Interview Report",new_x="LMARGIN",new_y="NEXT",align="C")

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica","I",8)
        self.cell(0,8,f"Page {self.page_no()}",align="C")


def generate_pdf(interview,user):
    os.makedirs(ActiveConfig.REPORTS_DIR,exist_ok=True)
    pdf=InterviewPDF()
    pdf.set_auto_page_break(auto=True,margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica","",11)
    pdf.multi_cell(0,7,clean_text(f"Candidate: {user.get('full_name',user.get('username','N/A'))}"))
    pdf.multi_cell(0,7,clean_text(f"Email: {user.get('email','N/A')}"))
    pdf.multi_cell(0,7,clean_text(f"Domain: {interview.get('domain','')}"))
    pdf.multi_cell(0,7,clean_text(f"Difficulty: {interview.get('difficulty','')}"))
    pdf.ln(4)

    scores=interview.get("session_scores",{})
    pdf.set_font("Helvetica","B",12)
    pdf.cell(0,8,"Session Scores",new_x="LMARGIN",new_y="NEXT")
    pdf.set_font("Helvetica","",10)
    for k,v in scores.items():
        pdf.cell(0,7,f"{k}: {v}",new_x="LMARGIN",new_y="NEXT")

    pdf.add_page()
    pdf.set_font("Helvetica","B",12)
    pdf.cell(0,8,"Questions",new_x="LMARGIN",new_y="NEXT")

    for i,q in enumerate(interview.get("questions",[]),1):
        ev=q.get("evaluation") or {}
        pdf.set_font("Helvetica","B",10)
        pdf.multi_cell(0,6,clean_text(f"Q{i}: {q.get('question_text','')}"))
        pdf.set_font("Helvetica","",9)
        ans=q.get("user_answer") or "(No answer)"
        pdf.multi_cell(0,5,clean_text("Answer: "+ans))
        pdf.multi_cell(0,5,clean_text("Feedback: "+ev.get("feedback","")))
        pdf.multi_cell(0,5,clean_text(f"Overall Score: {ev.get('overall_score',0)}"))
        for s in ev.get("strengths",[]):
            pdf.multi_cell(0,5,clean_text("* "+s))
        for s in ev.get("improvements",[]):
            pdf.multi_cell(0,5,clean_text("- "+s))
        pdf.ln(3)

    path=os.path.join(ActiveConfig.REPORTS_DIR,f"{interview['_id']}.pdf")
    pdf.output(path)
    return path
