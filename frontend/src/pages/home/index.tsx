import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import {
  BookOutlined,
  CheckCircleOutlined,
  CrownOutlined,
  DashboardOutlined,
  EyeOutlined,
  FileTextOutlined,
  IdcardOutlined,
  MedicineBoxOutlined,
  SafetyCertificateOutlined,
  SearchOutlined,
  StarOutlined,
  TeamOutlined,
  UserOutlined,
} from "@ant-design/icons";
import {
  Button,
  Card,
  Col,
  Flex,
  Row,
  Skeleton,
  Statistic,
  Tag,
  Typography,
} from "antd";
import {
  getActiveStaffCount,
  getActiveUsersCount,
  getSolvedCasesCount,
  type SolvedCasesCount,
} from "../../lib/api";
import { useAuth } from "../../store/authStore";

const { Title, Paragraph, Text } = Typography;

const policeRanks = [
  {
    title: "Cadet",
    icon: <UserOutlined />,
    description:
      "Responsible for filtering and initial validation of received complaints and sending them to higher ranks for case creation.",
  },
  {
    title: "Police Officer / Patrol Officer",
    icon: <SafetyCertificateOutlined />,
    description:
      "Through field activities, they report any suspicious phenomena or crimes they encounter for case creation.",
  },
  {
    title: "Detective",
    icon: <SearchOutlined />,
    description:
      "Searches for evidence and analyzes connections between them through reasoning. Reports suspects to the sergeant and participates in interrogations.",
  },
  {
    title: "Sergeant",
    icon: <StarOutlined />,
    description:
      "Main collaborator and supervisor of the detective. Issues arrest warrants and interrogation orders, determines probability of guilt.",
  },
  {
    title: "Captain",
    icon: <BookOutlined />,
    description: "Approves the case and sends it to the judiciary for trial.",
  },
  {
    title: "Police Chief",
    icon: <CrownOutlined />,
    description:
      "In critical crimes, refers suspects to the judiciary for trial instead of the captain.",
  },
  {
    title: "Coroner",
    icon: <MedicineBoxOutlined />,
    description:
      "Responsible for reviewing and approving or rejecting biological and medical evidence.",
  },
];

export default function HomePage() {
  const navigate = useNavigate();
  const { isAuthenticated } = useAuth();
  const [solvedCases, setSolvedCases] = useState<number | null>(null);
  const [activeOfficers, setActiveOfficers] = useState<number | null>(null);
  const [activeUsers, setActiveUsers] = useState<number | null>(null);
  const [statisticsError, setStatisticsError] = useState<string | null>(null);

  useEffect(() => {
    let isMounted = true;

    const loadStatistics = async () => {
      try {
        setStatisticsError(null);

        const [activeUsers, activeStaff, solvedCases]: [
          number,
          number,
          SolvedCasesCount,
        ] = await Promise.all([
          getActiveUsersCount(),
          getActiveStaffCount(),
          getSolvedCasesCount(),
        ]);

        if (!isMounted) return;

        setSolvedCases(solvedCases.count);
        setActiveOfficers(activeStaff);
        setActiveUsers(activeUsers);
      } catch (error) {
        if (!isMounted) return;
        setStatisticsError("Unable to load live department statistics.");
      }
    };

    void loadStatistics();

    return () => {
      isMounted = false;
    };
  }, []);

  return (
    <div className="min-h-screen">
      <section className="relative overflow-hidden py-20 px-4">
        <div className="max-w-7xl mx-auto text-center">
          <Tag>Official System</Tag>
          <Title level={1} className="mt-6 mb-4 text-4xl md:text-5xl font-bold">
            <SafetyCertificateOutlined className="mr-3" />
            Gotham City Police Department
          </Title>
          <Paragraph
            className="text-lg md:text-xl max-w-3xl mx-auto mb-8"
            type="secondary"
          >
            Automated Criminal Investigation Management System. Efficiently
            manage cases, evidence, and investigations with our modern web-based
            platform.
          </Paragraph>
          {statisticsError && (
            <Text type="danger">{statisticsError}</Text>
          )}
          <Flex gap="middle" justify="center" className="flex-wrap">
            <Button
              type="primary"
              size="large"
              icon={<FileTextOutlined />}
              onClick={() =>
                navigate(
                  isAuthenticated ? "/dashboard/complaints/file" : "/login",
                )
              }
            >
              File a Complaint
            </Button>
            <Button
              size="large"
              icon={<DashboardOutlined />}
              onClick={() =>
                navigate(isAuthenticated ? "/dashboard" : "/login")
              }
            >
              Dashboard
            </Button>
            <Button
              size="large"
              icon={<IdcardOutlined />}
              onClick={() =>
                navigate(isAuthenticated ? "/dashboard/complaints" : "/login")
              }
            >
              Check Case Status
            </Button>
          </Flex>
        </div>
      </section>

      <section className="py-16 px-4">
        <div className="max-w-7xl mx-auto">
          <Title level={2} className="text-center mb-12">
            Department Statistics
          </Title>
          <Row gutter={[24, 24]} justify="center">
            <Col xs={24} sm={8}>
              <Card>
                {solvedCases === null ? (
                  <div className="flex flex-col items-center">
                    <Skeleton.Input
                      active
                      style={{ width: 120, marginTop: 8, marginBottom: 8 }}
                    />
                  </div>
                ) : (
                  <Statistic
                    title="Solved Cases"
                    value={solvedCases}
                    prefix={<CheckCircleOutlined className="text-success" />}
                    classNames={{ content: "text-success" }}
                  />
                )}
              </Card>
            </Col>
            <Col xs={24} sm={8}>
              <Card>
                {activeOfficers === null ? (
                  <div className="flex flex-col items-center">
                    <Skeleton.Input
                      active
                      style={{ width: 120, marginTop: 8, marginBottom: 8 }}
                    />
                  </div>
                ) : (
                  <Statistic
                    title="Active Staff"
                    value={activeOfficers}
                    prefix={<TeamOutlined className="text-info" />}
                    classNames={{ content: "text-info" }}
                  />
                )}
              </Card>
            </Col>
            <Col xs={24} sm={8}>
              <Card>
                {activeUsers === null ? (
                  <div className="flex flex-col items-center">
                    <Skeleton.Input
                      active
                      style={{ width: 120, marginTop: 8, marginBottom: 8 }}
                    />
                  </div>
                ) : (
                  <Statistic
                    title="Active Users"
                    value={activeUsers}
                    prefix={<EyeOutlined className="text-warning" />}
                    classNames={{ content: "text-warning" }}
                  />
                )}
              </Card>
            </Col>
          </Row>
        </div>
      </section>

      <section className="py-16 px-4">
        <div className="max-w-7xl mx-auto">
          <Title level={2} className="text-center mb-4">
            Police Department Ranks
          </Title>
          <Paragraph className="text-center max-w-3xl mx-auto mb-12">
            Our department operates with a clear hierarchy ensuring efficient
            case management and investigation processes.
          </Paragraph>
          <Row gutter={[24, 24]}>
            {policeRanks.map((rank, index) => (
              <Col xs={24} sm={12} md={8} key={index}>
                <Card
                  className="h-full"
                  cover={
                    <div className="h-24 flex items-center justify-center text-5xl text-primary">
                      {rank.icon}
                    </div>
                  }
                >
                  <Card.Meta
                    title={<Title level={4}>{rank.title}</Title>}
                    description={
                      <Text type="secondary">{rank.description}</Text>
                    }
                  />
                </Card>
              </Col>
            ))}
          </Row>
        </div>
      </section>
    </div>
  );
}
