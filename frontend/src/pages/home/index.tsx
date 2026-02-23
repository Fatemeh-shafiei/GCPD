import {
  BookOutlined,
  CheckCircleOutlined,
  CrownOutlined,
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
import { Button, Card, Col, Flex, Row, Statistic, Tag, Typography } from "antd";

const { Title, Paragraph, Text } = Typography;

const statistics = {
  solvedCases: 1247,
  employees: 358,
  activeCases: 89,
};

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
          <Flex gap="middle" justify="center" className="flex-wrap">
            <Button type="primary" size="large" icon={<FileTextOutlined />}>
              File a Complaint
            </Button>
            <Button size="large" icon={<IdcardOutlined />}>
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
                <Statistic
                  title="Solved Cases"
                  value={statistics.solvedCases}
                  prefix={<CheckCircleOutlined className="text-success" />}
                  classNames={{ content: "text-success" }}
                />
              </Card>
            </Col>
            <Col xs={24} sm={8}>
              <Card>
                <Statistic
                  title="Active Officers"
                  value={statistics.employees}
                  prefix={<TeamOutlined className="text-info" />}
                  classNames={{ content: "text-info" }}
                />
              </Card>
            </Col>
            <Col xs={24} sm={8}>
              <Card>
                <Statistic
                  title="Active Cases"
                  value={statistics.activeCases}
                  prefix={<EyeOutlined className="text-warning" />}
                  classNames={{ content: "text-warning" }}
                />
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
