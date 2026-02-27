export const CaseStatusLabels: Record<string, string> = {
  created: "Created",
  under_captain_review: "Under Captain Review",
  investigation_by_detective: "Investigation by Detective",
  suspect_assigned: "Suspects Assigned",
  interrogation_started: "Interrogation Started",
  pre_trial_preparation: "Pre-trial Preparation",
  trial_held: "Trial Held",
  closed: "Closed",
};

export const CaseStatusColors: Record<string, string> = {
  created: "default",
  under_captain_review: "processing",
  investigation_by_detective: "blue",
  suspect_assigned: "gold",
  interrogation_started: "orange",
  pre_trial_preparation: "cyan",
  trial_held: "purple",
  closed: "success",
};

export function getCaseStatusLabel(status: string): string {
  return CaseStatusLabels[status] ?? status;
}

export function getCaseStatusColor(status: string): string {
  return CaseStatusColors[status] ?? "default";
}
