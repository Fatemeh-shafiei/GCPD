import { render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import CasesListPage from "./CasesListPage";

const mockNavigate = vi.fn();
const mockGetMyCases = vi.fn();
const mockGetMyComplainantCases = vi.fn();
const mockGetPublicCases = vi.fn();
const mockCreateCrimeSceneCase = vi.fn();

let mockUser: Record<string, unknown> | null = null;

vi.mock("react-router", () => ({
  useNavigate: () => mockNavigate,
}));

vi.mock("../../store/authStore", () => ({
  useAuth: () => ({
    user: mockUser,
  }),
}));

vi.mock("../../lib/api", () => ({
  getMyCases: (...args: unknown[]) => mockGetMyCases(...args),
  getMyComplainantCases: (...args: unknown[]) => mockGetMyComplainantCases(...args),
  getPublicCases: (...args: unknown[]) => mockGetPublicCases(...args),
  createCrimeSceneCase: (...args: unknown[]) => mockCreateCrimeSceneCase(...args),
}));

function makeCase(id: number, title: string) {
  return {
    id,
    title,
    location: "Central District",
    status: "created",
    created_at: "2026-04-06T08:00:00Z",
  };
}

describe("CasesListPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockUser = {
      id: 1,
      username: "citizen_user",
      main_role: "Citizen",
    };
    mockGetMyCases.mockResolvedValue([]);
    mockGetMyComplainantCases.mockResolvedValue([]);
    mockGetPublicCases.mockResolvedValue([]);
    mockCreateCrimeSceneCase.mockResolvedValue({ id: 99 });
  });

  it("renders a public cases section for normal users", async () => {
    mockGetPublicCases.mockResolvedValue([makeCase(7, "Open Theft Case")]);

    render(<CasesListPage />);

    expect(await screen.findByText("Public Cases")).toBeInTheDocument();
    expect(screen.getByText("Open Theft Case")).toBeInTheDocument();
    expect(
      screen.getByText(
        "Publicly visible case information that any signed-in user can browse.",
      ),
    ).toBeInTheDocument();
  });

  it("shows only the public-safe action set in the public cases section", async () => {
    mockGetPublicCases.mockResolvedValue([makeCase(7, "Open Theft Case")]);

    render(<CasesListPage />);

    const publicCard = await screen.findByText("Public Cases");
    const cardBody = publicCard.closest(".ant-card") as HTMLElement | null;
    expect(cardBody).not.toBeNull();

    if (!cardBody) {
      throw new Error("Public cases card not found");
    }

    const scoped = within(cardBody);
    expect(scoped.getByRole("button", { name: "View" })).toBeInTheDocument();
    expect(scoped.queryByRole("button", { name: "Evidence" })).not.toBeInTheDocument();
    expect(scoped.queryByRole("button", { name: "Board" })).not.toBeInTheDocument();
    expect(scoped.queryByRole("button", { name: "Report" })).not.toBeInTheDocument();
  });

  it("hides the create case form for users without creation rights", async () => {
    render(<CasesListPage />);

    await screen.findByText("Cases");
    expect(screen.queryByText("Create Crime Scene Case")).not.toBeInTheDocument();
  });

  it("shows the create form for police roles and keeps space above the submit button", async () => {
    mockUser = {
      id: 2,
      username: "officer_user",
      main_role: "Police Officer",
    };

    render(<CasesListPage />);

    expect(await screen.findByText("Create Crime Scene Case")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Add Witness" })).toBeInTheDocument();

    const createButton = screen.getByRole("button", { name: "Create Case" });
    expect(createButton.parentElement?.getAttribute("style")).toContain(
      "margin-top: 16px",
    );
  });
});
