import { useNavigate, useParams } from "react-router";
import { Card, Typography, Row, Col, Button, Space, Alert } from "antd";
import {
  UserOutlined,
  ExperimentOutlined,
  CarOutlined,
  IdcardOutlined,
  FileOutlined,
  ArrowLeftOutlined,
} from "@ant-design/icons";
import { EvidenceType, EvidenceTypeLabels } from "../../types/evidence";

const { Title, Text } = Typography;

interface EvidenceTypeOption {
  type: EvidenceType;
  icon: React.ReactNode;
  description: string;
  color: string;
}

const evidenceTypes: EvidenceTypeOption[] = [
  {
    type: EvidenceType.TESTIMONY,
    icon: <UserOutlined style={{ fontSize: 48 }} />,
    description:
      "Record witness testimonies and statements from local residents",
    color: "#1890ff",
  },
  {
    type: EvidenceType.BIOLOGICAL,
    icon: <ExperimentOutlined style={{ fontSize: 48 }} />,
    description:
      "Submit biological and medical evidence (blood, hair, fingerprints, DNA)",
    color: "#52c41a",
  },
  {
    type: EvidenceType.VEHICLE,
    icon: <CarOutlined style={{ fontSize: 48 }} />,
    description: "Register vehicle information (license plate, model, color)",
    color: "#faad14",
  },
  {
    type: EvidenceType.IDENTIFICATION,
    icon: <IdcardOutlined style={{ fontSize: 48 }} />,
    description:
      "Add identification documents (national ID, passport, driver's license)",
    color: "#722ed1",
  },
  {
    type: EvidenceType.OTHER,
    icon: <FileOutlined style={{ fontSize: 48 }} />,
    description: "Register other items and miscellaneous evidence",
    color: "#13c2c2",
  },
];

export default function EvidenceTypeSelector() {
  const navigate = useNavigate();
  const { caseId } = useParams<{ caseId: string }>();

  const handleSelectType = (type: EvidenceType) => {
    navigate(`/dashboard/cases/${caseId}/evidence/new/${type}`);
  };

  const handleBack = () => {
    navigate(`/dashboard/cases/${caseId}/evidence`);
  };

  return (
    <Card
      title={
        <Space>
          <Button icon={<ArrowLeftOutlined />} onClick={handleBack}>
            Back
          </Button>
          <Title level={4} style={{ margin: 0 }}>
            Select Evidence Type
          </Title>
        </Space>
      }
    >
      <Alert
        type="info"
        showIcon
        message="Choose the type of evidence you want to register"
        description="Each evidence type has specific fields. Select the one that best matches your evidence."
        style={{ marginBottom: 24 }}
      />

      <Row gutter={[24, 24]}>
        {evidenceTypes.map((option) => (
          <Col xs={24} sm={12} md={8} key={option.type}>
            <Card
              hoverable
              onClick={() => handleSelectType(option.type)}
              style={{
                height: "100%",
                textAlign: "center",
                borderColor: option.color,
                borderWidth: 2,
              }}
              bodyStyle={{ padding: "24px 16px" }}
            >
              <div style={{ color: option.color, marginBottom: 16 }}>
                {option.icon}
              </div>
              <Title level={5} style={{ marginBottom: 8 }}>
                {EvidenceTypeLabels[option.type]}
              </Title>
              <Text type="secondary" style={{ display: "block" }}>
                {option.description}
              </Text>
              <Button
                type="primary"
                style={{ marginTop: 16, backgroundColor: option.color }}
              >
                Select
              </Button>
            </Card>
          </Col>
        ))}
      </Row>
    </Card>
  );
}
