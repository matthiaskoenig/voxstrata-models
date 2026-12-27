import type { Composition, Message, Readiness } from "../api/types";

export interface Board {
  doc: Composition | null;
  readiness?: Readiness;
  errors: Message[];
  building: boolean;
}

export interface Step {
  status: "waiting" | "ok" | "error" | "warning";
  label: string;
}

export function modelReport(editor: Board) {
  const report = editor.readiness;
  const steps: Step[] = [
    { status: "waiting", label: "SBML" },
    { status: "waiting", label: "Tissue mapping" },
  ];
  if (!editor.doc || editor.building) {
    steps[0]!.label = editor.doc ? "Checking SBML…" : "No composition";
    return { steps, reason: null, ready: false };
  }

  const model = report ? report.sbml : editor.errors[0]?.message;
  if (model) {
    const code = editor.errors[0]?.code;
    const sbml =
      report?.sbml ||
      ["unit-mismatch", "conversion-factor", "flatten", "flat-sbml"].includes(code ?? "");
    steps[0] = { status: "error", label: sbml ? "SBML blocked" : "Build blocked" };
    return { steps, reason: model, ready: false };
  }
  if (!report) {
    steps[0]!.label = "Awaiting validation";
    return { steps, reason: null, ready: false };
  }
  steps[0] = { status: "ok", label: "SBML valid" };
  if (report.tissue) {
    steps[1] = { status: "warning", label: "Tissue incomplete" };
    return { steps, reason: report.tissue, ready: false };
  }
  steps[1] = { status: "ok", label: "Tissue mapped" };
  return { steps, reason: null, ready: true };
}
