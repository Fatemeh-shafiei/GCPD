import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import RewardsPage from "./RewardsPage";

const mockCreateRewardReport = vi.fn();
const mockGetIntenseWantedSuspects = vi.fn();
const mockGetMyRewards = vi.fn();
const mockGetRewardReport = vi.fn();
const mockGetRewardReports = vi.fn();
const mockReviewRewardReport = vi.fn();
const mockValidateRewardCode = vi.fn();
const mockUseAuth = vi.fn();

vi.mock("../../store/authStore", () => ({
  useAuth: () => mockUseAuth(),
}));

vi.mock("../../lib/api", () => ({
  createRewardReport: (...args: unknown[]) => mockCreateRewardReport(...args),
  getIntenseWantedSuspects: (...args: unknown[]) =>
    mockGetIntenseWantedSuspects(...args),
  getMyRewards: (...args: unknown[]) => mockGetMyRewards(...args),
  getRewardReport: (...args: unknown[]) => mockGetRewardReport(...args),
  getRewardReports: (...args: unknown[]) => mockGetRewardReports(...args),
  reviewRewardReport: (...args: unknown[]) => mockReviewRewardReport(...args),
  validateRewardCode: (...args: unknown[]) => mockValidateRewardCode(...args),
}));

describe("RewardsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockUseAuth.mockReturnValue({
      user: {
        id: 1,
        username: "informant_user",
        main_role: "Citizen",
      },
    });
    mockGetIntenseWantedSuspects.mockResolvedValue([
      {
        id: 5,
        full_name: "Nina Pursuit",
        crime_level: "Level 4 (Severe crime)",
        days_under_pursuit: 45,
        wanted_score: 180,
        reward_amount: 3600000000,
        status: "intense_wanted",
        crime_level_raw: 4,
        photo: null,
        national_id: "0000000013",
        role_name: "Citizen",
      },
    ]);
    mockGetRewardReports.mockResolvedValue([
      {
        id: 11,
        informant_id: 1,
        suspect_id: 4,
        case_id: 2,
        status: "pending_officer_review",
        can_review_as_officer: true,
        can_review_as_investigator: false,
        description: "Caller has more details.",
        officer_review_note: "",
        investigator_review_note: "",
        issued_reward: null,
        info: {},
        created_at: "2026-04-06T08:00:00Z",
        updated_at: "2026-04-06T08:00:00Z",
      },
    ]);
    mockGetMyRewards.mockResolvedValue([]);
    mockGetRewardReport.mockResolvedValue({
      id: 11,
      informant_id: 1,
      suspect_id: 4,
      case_id: 2,
      status: "pending_officer_review",
      can_review_as_officer: true,
      can_review_as_investigator: false,
      description: "Caller has more details.",
      officer_review_note: "Waiting for confirmation",
      investigator_review_note: "",
      issued_reward: null,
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
    await user.click(screen.getByLabelText("Suspect (optional)"));
    await user.click(screen.getByText(/Nina Pursuit/));
    await user.type(screen.getByLabelText("Description (optional)"), "Observed movement near the port.");
    await user.click(screen.getByRole("button", { name: /add detail/i }));
    await user.type(screen.getByLabelText("Label"), "Source");
    await user.type(screen.getByLabelText("Value"), "Anonymous caller");
    await user.click(screen.getByRole("button", { name: "Submit Report" }));

    await waitFor(() => {
      expect(mockCreateRewardReport).toHaveBeenCalledWith({
        case_id: 12,
        suspect_id: 5,
        description: "Observed movement near the port.",
        info: {
          Source: "Anonymous caller",
        },
      });
    });
  });

  it("shows a clear error when both case id and suspect id are missing", async () => {
    const user = userEvent.setup();
    render(<RewardsPage />);

    await screen.findByText("Submit Reward Report");
    await user.type(
      screen.getByLabelText("Description (optional)"),
      "Observed movement near the port.",
    );
    await user.click(screen.getByRole("button", { name: "Submit Report" }));

    await waitFor(() => {
      expect(mockCreateRewardReport).not.toHaveBeenCalled();
    });
    expect(
      screen.getByText("Please provide at least a Case ID or a Suspect ID."),
    ).toBeInTheDocument();
  });

  it("shows a clear error when description and additional details are both empty", async () => {
    const user = userEvent.setup();
    render(<RewardsPage />);

    await screen.findByText("Submit Reward Report");
    await user.type(screen.getByLabelText("Case ID (optional)"), "12");
    await user.click(screen.getByRole("button", { name: "Submit Report" }));

    await waitFor(() => {
      expect(mockCreateRewardReport).not.toHaveBeenCalled();
    });
    expect(
      screen.getByText(
        "Please provide a description or add at least one additional detail.",
      ),
    ).toBeInTheDocument();
  });

  it("renders backend validation errors inside the submit card", async () => {
    const user = userEvent.setup();
    mockCreateRewardReport.mockRejectedValueOnce(
      new Error("suspect_id: No suspect found for the provided suspect ID."),
    );

    render(<RewardsPage />);

    await screen.findByText("Submit Reward Report");
    await user.click(screen.getByLabelText("Suspect (optional)"));
    await user.click(screen.getByText(/Nina Pursuit/));
    await user.type(
      screen.getByLabelText("Description (optional)"),
      "Observed movement near the port.",
    );
    await user.click(screen.getByRole("button", { name: "Submit Report" }));

    expect(
      await screen.findByText("Unable to submit reward report"),
    ).toBeInTheDocument();
    expect(
      screen.getByText("suspect_id: No suspect found for the provided suspect ID."),
    ).toBeInTheDocument();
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

  it("does not show review actions for a report the current user cannot review", async () => {
    render(<RewardsPage />);

    await screen.findByText("Reward Reports");

    expect(
      screen.queryByRole("button", { name: "Officer Approve" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Investigator Approve" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Reject" }),
    ).not.toBeInTheDocument();
  });

  it("shows officer approval only for police officer users", async () => {
    mockUseAuth.mockReturnValue({
      user: {
        id: 2,
        username: "officer_user",
        main_role: "Police Officer",
      },
    });

    render(<RewardsPage />);

    await screen.findByText("Reward Reports");

    expect(
      screen.getByRole("button", { name: "Officer Approve" }),
    ).toBeInTheDocument();
  });

  it("shows investigator actions only for detective users", async () => {
    mockUseAuth.mockReturnValue({
      user: {
        id: 3,
        username: "detective_user",
        main_role: "Detective",
      },
    });
    mockGetRewardReports.mockResolvedValue([
      {
        id: 12,
        informant_id: 9,
        suspect_id: 5,
        case_id: 3,
        status: "pending_investigator_review",
        can_review_as_officer: false,
        can_review_as_investigator: true,
        description: "Detective review target.",
        officer_review_note: "Forwarded",
        investigator_review_note: "",
        issued_reward: null,
        info: {},
        created_at: "2026-04-06T08:00:00Z",
        updated_at: "2026-04-06T08:00:00Z",
      },
    ]);

    render(<RewardsPage />);

    await screen.findByText("Reward Reports");

    expect(
      screen.getByRole("button", { name: "Investigator Approve" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Reject" }),
    ).toBeInTheDocument();
  });

  it("asks detective for reward amount when approving a case-only report", async () => {
    const user = userEvent.setup();
    mockUseAuth.mockReturnValue({
      user: {
        id: 3,
        username: "detective_user",
        main_role: "Detective",
      },
    });
    mockGetRewardReports.mockResolvedValue([
      {
        id: 13,
        informant_id: 9,
        suspect_id: null,
        case_id: 3,
        status: "pending_investigator_review",
        can_review_as_officer: false,
        can_review_as_investigator: true,
        description: "Case-only detective review target.",
        officer_review_note: "Forwarded",
        investigator_review_note: "",
        issued_reward: null,
        info: {},
        created_at: "2026-04-06T08:00:00Z",
        updated_at: "2026-04-06T08:00:00Z",
      },
    ]);

    render(<RewardsPage />);

    await screen.findByText("Reward Reports");
    await user.click(screen.getByRole("button", { name: "Investigator Approve" }));

    expect(
      screen.getByText("Reward amount for this case-only report:"),
    ).toBeInTheDocument();
  });

  it("shows issued reward code and amount for the informant on approved reports", async () => {
    mockGetMyRewards.mockResolvedValue([
      {
        id: 7,
        report_id: 14,
        report_status: "approved",
        case_id: 2,
        suspect_id: 4,
        amount: 2500000,
        reward_code: "AB12CD34EF56",
        is_active: true,
        created_at: "2026-04-07T09:30:00Z",
        updated_at: "2026-04-07T09:30:00Z",
      },
    ]);
    mockGetRewardReports.mockResolvedValue([
      {
        id: 14,
        informant_id: 1,
        suspect_id: 4,
        case_id: 2,
        status: "approved",
        can_review_as_officer: false,
        can_review_as_investigator: false,
        description: "Approved report.",
        officer_review_note: "Forwarded",
        investigator_review_note: "Approved",
        issued_reward: {
          id: 7,
          amount: 2500000,
          reward_code: "AB12CD34EF56",
          is_active: true,
          created_at: "2026-04-07T09:30:00Z",
        },
        info: {},
        created_at: "2026-04-06T08:00:00Z",
        updated_at: "2026-04-07T09:30:00Z",
      },
    ]);
    mockGetRewardReport.mockResolvedValue({
      id: 14,
      informant_id: 1,
      suspect_id: 4,
      case_id: 2,
      status: "approved",
      can_review_as_officer: false,
      can_review_as_investigator: false,
      description: "Approved report.",
      officer_review_note: "Forwarded",
      investigator_review_note: "Approved",
      issued_reward: {
        id: 7,
        amount: 2500000,
        reward_code: "AB12CD34EF56",
        is_active: true,
        created_at: "2026-04-07T09:30:00Z",
      },
      info: {},
      created_at: "2026-04-06T08:00:00Z",
      updated_at: "2026-04-07T09:30:00Z",
    });

    const user = userEvent.setup();
    render(<RewardsPage />);

    expect(await screen.findByText("Issued Rewards")).toBeInTheDocument();
    expect(
      screen.getAllByText((_content, element) => {
        return element?.textContent === "AB12CD34EF56";
      }).length,
    ).toBeGreaterThan(0);

    await user.click(screen.getByRole("button", { name: "Details" }));

    expect(await screen.findByText("Issued Reward")).toBeInTheDocument();
    expect(screen.getAllByText("AB12CD34EF56").length).toBeGreaterThan(0);
    expect(
      screen.getAllByText((_content, element) => {
        return element?.textContent === "Amount: 2,500,000";
      }).length,
    ).toBeGreaterThan(0);
  });
});
