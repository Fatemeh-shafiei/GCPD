import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import RewardsPage from "./RewardsPage";

const mockCreateRewardReport = vi.fn();
const mockGetRewardReport = vi.fn();
const mockGetRewardReports = vi.fn();
const mockReviewRewardReport = vi.fn();
const mockValidateRewardCode = vi.fn();

vi.mock("../../store/authStore", () => ({
  useAuth: () => ({
    user: {
      id: 1,
      username: "informant_user",
      main_role: "Citizen",
    },
  }),
}));

vi.mock("../../lib/api", () => ({
  createRewardReport: (...args: unknown[]) => mockCreateRewardReport(...args),
  getRewardReport: (...args: unknown[]) => mockGetRewardReport(...args),
  getRewardReports: (...args: unknown[]) => mockGetRewardReports(...args),
  reviewRewardReport: (...args: unknown[]) => mockReviewRewardReport(...args),
  validateRewardCode: (...args: unknown[]) => mockValidateRewardCode(...args),
}));

describe("RewardsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockGetRewardReports.mockResolvedValue([
      {
        id: 11,
        informant_id: 1,
        suspect_id: 4,
        case_id: 2,
        status: "pending_officer_review",
        description: "Caller has more details.",
        officer_review_note: "",
        investigator_review_note: "",
        info: {},
        created_at: "2026-04-06T08:00:00Z",
        updated_at: "2026-04-06T08:00:00Z",
      },
    ]);
    mockGetRewardReport.mockResolvedValue({
      id: 11,
      informant_id: 1,
      suspect_id: 4,
      case_id: 2,
      status: "pending_officer_review",
      description: "Caller has more details.",
      officer_review_note: "Waiting for confirmation",
      investigator_review_note: "",
      info: {
        Source: "Anonymous caller",
        Contact: "Burner phone",
      },
      created_at: "2026-04-06T08:00:00Z",
      updated_at: "2026-04-06T08:00:00Z",
    });
    mockCreateRewardReport.mockResolvedValue({ id: 99 });
    mockReviewRewardReport.mockResolvedValue({ id: 11, status: "approved", message: "ok" });
    mockValidateRewardCode.mockResolvedValue({ valid: false, message: "Invalid" });
  });

  it("submits additional detail rows as a structured info object", async () => {
    const user = userEvent.setup();
    render(<RewardsPage />);

    await screen.findByText("Submit Reward Report");

    await user.type(screen.getByLabelText("Case ID (optional)"), "12");
    await user.type(screen.getByLabelText("Description (optional)"), "Observed movement near the port.");
    await user.click(screen.getByRole("button", { name: /add detail/i }));
    await user.type(screen.getByLabelText("Label"), "Source");
    await user.type(screen.getByLabelText("Value"), "Anonymous caller");
    await user.click(screen.getByRole("button", { name: "Submit Report" }));

    await waitFor(() => {
      expect(mockCreateRewardReport).toHaveBeenCalledWith({
        case_id: 12,
        suspect_id: undefined,
        description: "Observed movement near the port.",
        info: {
          Source: "Anonymous caller",
        },
      });
    });
  });

  it("shows reward info in readable detail cards instead of raw JSON", async () => {
    const user = userEvent.setup();
    render(<RewardsPage />);

    await screen.findByText("Reward Reports");
    await user.click(screen.getByRole("button", { name: "Details" }));

    expect(await screen.findByText("Additional Details")).toBeInTheDocument();
    expect(screen.getByText("Source")).toBeInTheDocument();
    expect(screen.getByText("Anonymous caller")).toBeInTheDocument();
    expect(screen.queryByText("Info (JSON)")).not.toBeInTheDocument();
  });
});
