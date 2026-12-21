import { jsPDF } from "jspdf";
import type { InterviewAnswerRecord } from "../types";

interface PdfReportInput {
  role: string;
  category: string;
  mode: string;
  difficulty: string;
  candidateName?: string;
  overallFeedback: string;
  averageScore: number | null;
  answers: InterviewAnswerRecord[];
  createdAt?: string | null;
}

export function exportInterviewReportPdf(input: PdfReportInput): void {
  const pdf = new jsPDF("p", "mm", "a4");
  const pageWidth = pdf.internal.pageSize.getWidth();
  const pageHeight = pdf.internal.pageSize.getHeight();
  const margin = 18;
  const maxWidth = pageWidth - margin * 2;
  let y = 0;

  const ensureSpace = (needed: number) => {
    if (y + needed > pageHeight - 18) {
      pdf.addPage();
      y = margin + 4;
    }
  };

  pdf.setFillColor(15, 118, 110);
  pdf.rect(0, 0, pageWidth, 34, "F");

  pdf.setTextColor(255, 255, 255);
  pdf.setFont("helvetica", "bold");
  pdf.setFontSize(20);
  pdf.text("PREPPILOT AI", margin, 16);

  pdf.setFont("helvetica", "normal");
  pdf.setFontSize(9.5);
  pdf.text("INTERVIEW ASSESSMENT REPORT", margin, 24);

  const dateLabel = input.createdAt
    ? new Date(input.createdAt).toLocaleDateString("en-US", {
        year: "numeric",
        month: "long",
        day: "numeric",
      })
    : new Date().toLocaleDateString("en-US", {
        year: "numeric",
        month: "long",
        day: "numeric",
      });
  pdf.text(dateLabel, pageWidth - margin, 24, { align: "right" });

  y = 44;
  pdf.setTextColor(17, 24, 39);
  pdf.setFontSize(10);

  const metaRows: Array<[string, string]> = [
    ["Target Role", input.role],
    ["Interview Type", `${input.category.toUpperCase()} (${input.mode.toUpperCase()} • ${input.difficulty})`],
    ["Average Score", input.averageScore !== null ? `${input.averageScore}/10` : "Not scored"],
  ];
  if (input.candidateName) {
    metaRows.unshift(["Candidate", input.candidateName]);
  }

  for (const [label, value] of metaRows) {
    pdf.setFont("helvetica", "bold");
    pdf.text(`${label}:`, margin, y);
    pdf.setFont("helvetica", "normal");
    pdf.text(value, margin + 34, y);
    y += 6;
  }

  y += 4;
  pdf.setDrawColor(229, 231, 235);
  pdf.line(margin, y, pageWidth - margin, y);
  y += 8;

  if (input.overallFeedback) {
    pdf.setFont("helvetica", "bold");
    pdf.setFontSize(12);
    pdf.setTextColor(15, 118, 110);
    pdf.text("EXECUTIVE SUMMARY", margin, y);
    y += 7;

    pdf.setFont("helvetica", "normal");
    pdf.setFontSize(9.5);
    pdf.setTextColor(55, 65, 81);
    const lines = pdf.splitTextToSize(input.overallFeedback, maxWidth) as string[];
    for (const line of lines) {
      ensureSpace(6);
      pdf.text(line, margin, y);
      y += 5;
    }
    y += 6;
  }

  input.answers.forEach((item, index) => {
    ensureSpace(30);
    pdf.setFillColor(244, 244, 242);
    pdf.rect(margin - 2, y - 4.5, maxWidth + 4, 8, "F");

    pdf.setFont("helvetica", "bold");
    pdf.setFontSize(10.5);
    pdf.setTextColor(17, 24, 39);
    const scoreTag = item.score !== null ? `Score: ${item.score}/10` : "";
    pdf.text(`QUESTION ${index + 1}`, margin, y + 1);
    if (scoreTag) {
      pdf.text(scoreTag, pageWidth - margin, y + 1, { align: "right" });
    }
    y += 10;

    pdf.setFont("helvetica", "bold");
    pdf.setFontSize(10.5);
    const qLines = pdf.splitTextToSize(item.question, maxWidth) as string[];
    for (const line of qLines) {
      ensureSpace(6);
      pdf.text(line, margin, y);
      y += 5.5;
    }
    y += 2;

    if (item.transcript || item.answer) {
      pdf.setFont("helvetica", "bold");
      pdf.setFontSize(9);
      pdf.setTextColor(107, 114, 128);
      ensureSpace(8);
      pdf.text("CANDIDATE RESPONSE", margin, y);
      y += 5;

      pdf.setFont("helvetica", "italic");
      pdf.setTextColor(55, 65, 81);
      const ansLines = pdf.splitTextToSize(item.transcript || item.answer, maxWidth) as string[];
      for (const line of ansLines) {
        ensureSpace(5);
        pdf.text(line, margin, y);
        y += 4.8;
      }
      y += 3;
    }

    if (item.feedback) {
      pdf.setFont("helvetica", "bold");
      pdf.setFontSize(9);
      pdf.setTextColor(15, 118, 110);
      ensureSpace(8);
      pdf.text("EVALUATION", margin, y);
      y += 5;

      pdf.setFont("helvetica", "normal");
      pdf.setTextColor(31, 41, 55);
      const fbLines = pdf.splitTextToSize(item.feedback, maxWidth) as string[];
      for (const line of fbLines) {
        ensureSpace(5);
        pdf.text(line, margin, y);
        y += 4.8;
      }
    }
    y += 7;
  });

  const totalPages = pdf.getNumberOfPages();
  for (let page = 1; page <= totalPages; page++) {
    pdf.setPage(page);
    pdf.setFontSize(8);
    pdf.setTextColor(107, 114, 128);
    pdf.text(
      `PrepPilot AI Assessment Report • Page ${page} of ${totalPages}`,
      pageWidth / 2,
      pageHeight - 10,
      { align: "center" }
    );
  }

  const slug = input.role.toLowerCase().replace(/[^a-z0-9]+/g, "-");
  pdf.save(`preppilot-report-${slug}-${new Date().toISOString().slice(0, 10)}.pdf`);
}

export interface ReadinessPdfInput {
  candidateName: string;
  targetRole: string;
  overallReadinessPct: number | null;
  measuredDimensions: number;
  totalDimensions: number;
  skills: Array<{
    label: string;
    scorePct: number | null;
    sourceType: string;
    note: string;
  }>;
  recommendations: string[];
  disclaimer: string;
}

export function exportReadinessSummaryPdf(input: ReadinessPdfInput): void {
  const pdf = new jsPDF("p", "mm", "a4");
  const pageWidth = pdf.internal.pageSize.getWidth();
  const margin = 18;
  const maxWidth = pageWidth - margin * 2;

  pdf.setFillColor(15, 92, 86);
  pdf.rect(0, 0, pageWidth, 32, "F");
  pdf.setTextColor(255, 255, 255);
  pdf.setFont("helvetica", "bold");
  pdf.setFontSize(18);
  pdf.text("PREPPILOT AI — PLACEMENT READINESS REPORT", margin, 16);
  pdf.setFont("helvetica", "normal");
  pdf.setFontSize(9.5);
  pdf.text(
    `${input.candidateName} • ${input.targetRole} • ${new Date().toLocaleDateString()}`,
    margin,
    24
  );

  let y = 44;
  pdf.setTextColor(20, 23, 26);
  pdf.setFont("helvetica", "bold");
  pdf.setFontSize(12);
  pdf.text(
    `Overall Readiness: ${
      input.overallReadinessPct !== null ? `${input.overallReadinessPct}%` : "Not yet established"
    } (${input.measuredDimensions}/${input.totalDimensions} dimensions measured)`,
    margin,
    y
  );
  y += 10;

  pdf.setFontSize(10);
  pdf.text("SKILL BREAKDOWN", margin, y);
  y += 6;

  pdf.setFont("helvetica", "normal");
  pdf.setFontSize(9.5);
  for (const s of input.skills) {
    const scoreStr = s.scorePct !== null ? `${s.scorePct}%` : "Not measured";
    const srcTag = s.sourceType === "objective" ? "Objective" : s.sourceType === "blended" ? "Blended" : "AI Qualitative";
    pdf.text(`${s.label} (${srcTag}): ${scoreStr}`, margin, y);
    y += 6;
  }

  y += 4;
  pdf.setFont("helvetica", "bold");
  pdf.setFontSize(10);
  pdf.text("IMPROVEMENT RECOMMENDATIONS", margin, y);
  y += 6;

  pdf.setFont("helvetica", "normal");
  pdf.setFontSize(9.5);
  for (const rec of input.recommendations) {
    const lines = pdf.splitTextToSize(`- ${rec}`, maxWidth) as string[];
    for (const line of lines) {
      pdf.text(line, margin, y);
      y += 5;
    }
  }

  y += 6;
  pdf.setTextColor(107, 114, 128);
  pdf.setFontSize(8.5);
  const discLines = pdf.splitTextToSize(input.disclaimer, maxWidth) as string[];
  for (const line of discLines) {
    pdf.text(line, margin, y);
    y += 4.5;
  }

  pdf.save(`preppilot-readiness-${new Date().toISOString().slice(0, 10)}.pdf`);
}
