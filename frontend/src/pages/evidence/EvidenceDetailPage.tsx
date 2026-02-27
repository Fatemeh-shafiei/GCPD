import {
  ArrowLeftOutlined,
  PaperClipOutlined,
  PictureOutlined,
} from "@ant-design/icons";
import {
  Alert,
  Button,
  Card,
  Descriptions,
  Divider,
  Image,
  List,
  Modal,
  Space,
  Skeleton,
  Tag,
  Typography,
  Grid,
} from "antd";
import dayjs from "dayjs";
import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router";
import { getEvidence } from "../../lib/api";
import type {
  BiologicalDetails,
  Evidence,
  IdentificationDetails,
  TestimonyDetails,
  VehicleDetails,
} from "../../types/evidence";
import {
  DocumentTypeLabels,
  EvidenceType,
  EvidenceTypeLabels,
  SampleTypeLabels,
} from "../../types/evidence";

const { Title, Text, Paragraph } = Typography;
const { useBreakpoint } = Grid;

export default function EvidenceDetailPage() {
  const navigate = useNavigate();
  const screens = useBreakpoint();
  const { caseId, evidenceId } = useParams<{
    caseId: string;
    evidenceId: string;
  }>();
  const [evidence, setEvidence] = useState<Evidence | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [imagePreview, setImagePreview] = useState<string | null>(null);

  useEffect(() => {
    loadEvidence();
  }, [evidenceId]);

  const loadEvidence = async () => {
    if (!evidenceId) return;

    setLoading(true);
    setError(null);

    try {
      const data = await getEvidence(parseInt(evidenceId));
      setEvidence(data);
    } catch (err: any) {
      setError(err.message || "Failed to load evidence");
    } finally {
      setLoading(false);
    }
  };

  const handleBack = () => {
    navigate(`/dashboard/cases/${caseId}/evidence`);
  };

  const renderTypeSpecificDetails = () => {
    if (!evidence) return null;

    const details = evidence.details as any;

    switch (evidence.evidence_type) {
      case "testimony":
        return renderTestimonyDetails(details as TestimonyDetails);
      case "biological":
        return renderBiologicalDetails(details as BiologicalDetails);
      case "vehicle":
        return renderVehicleDetails(details as VehicleDetails);
      case "identification":
        return renderIdentificationDetails(details as IdentificationDetails);
      case "other":
        return renderOtherDetails();
      default:
        return null;
    }
  };

  const renderTestimonyDetails = (details: TestimonyDetails) => {
    return (
      <>
        <Descriptions.Item label="Witness">
          {details.witness ? `User #${details.witness}` : "Not specified"}
        </Descriptions.Item>
        <Descriptions.Item label="Transcript">
          {details.transcript || "No transcript"}
        </Descriptions.Item>
        {details.recording && (
          <Descriptions.Item label="Recording">
            <Button
              type="link"
              icon={<PaperClipOutlined />}
              href={details.recording}
              target="_blank"
            >
              Download Recording
            </Button>
          </Descriptions.Item>
        )}
        {details.documents && (
          <Descriptions.Item label="Documents">
            <Button
              type="link"
              icon={<PaperClipOutlined />}
              href={details.documents}
              target="_blank"
            >
              Download Documents
            </Button>
          </Descriptions.Item>
        )}
      </>
    );
  };

  const renderBiologicalDetails = (details: BiologicalDetails) => {
    return (
      <>
        <Descriptions.Item label="Sample Type">
          <Tag color="green">
            {SampleTypeLabels[
              details.sample_type as keyof typeof SampleTypeLabels
            ] || details.sample_type}
          </Tag>
        </Descriptions.Item>
        {details.photos && (
          <Descriptions.Item label="Photos">
            <Button
              type="link"
              icon={<PictureOutlined />}
              onClick={() => setImagePreview(details.photos!)}
            >
              View Photos
            </Button>
          </Descriptions.Item>
        )}
        {details.lab_report && (
          <Descriptions.Item label="Lab Report">
            <Button
              type="link"
              icon={<PaperClipOutlined />}
              href={details.lab_report}
              target="_blank"
            >
              Download Lab Report
            </Button>
          </Descriptions.Item>
        )}
        {details.dna_result && (
          <Descriptions.Item label="DNA Result">
            <Paragraph copyable>{details.dna_result}</Paragraph>
          </Descriptions.Item>
        )}
        {details.coroner && (
          <Descriptions.Item label="Coroner">
            User #{details.coroner}
          </Descriptions.Item>
        )}
      </>
    );
  };

  const renderVehicleDetails = (details: VehicleDetails) => {
    return (
      <>
        <Descriptions.Item label="Number Type">
          <Tag color={details.is_license ? "blue" : "orange"}>
            {details.is_license ? "License Plate" : "Chassis/Serial"}
          </Tag>
        </Descriptions.Item>
        <Descriptions.Item label="Number">
          <Text strong>{details.number}</Text>
        </Descriptions.Item>
        <Descriptions.Item label="Model">
          {details.model || "Not specified"}
        </Descriptions.Item>
        <Descriptions.Item label="Color">
          {details.color || "Not specified"}
        </Descriptions.Item>
        {details.photos && (
          <Descriptions.Item label="Photos">
            <Button
              type="link"
              icon={<PictureOutlined />}
              onClick={() => setImagePreview(details.photos!)}
            >
              View Photos
            </Button>
          </Descriptions.Item>
        )}
        {details.registration_doc && (
          <Descriptions.Item label="Registration">
            <Button
              type="link"
              icon={<PaperClipOutlined />}
              href={details.registration_doc}
              target="_blank"
            >
              View Document
            </Button>
          </Descriptions.Item>
        )}
      </>
    );
  };

  const renderIdentificationDetails = (details: IdentificationDetails) => {
    return (
      <>
        <Descriptions.Item label="Document Type">
          <Tag color="purple">
            {DocumentTypeLabels[
              details.document_type as keyof typeof DocumentTypeLabels
            ] || details.document_type}
          </Tag>
        </Descriptions.Item>
        {details.owner && (
          <Descriptions.Item label="Owner">
            User #{details.owner}
          </Descriptions.Item>
        )}
        {details.document_scan && (
          <Descriptions.Item label="Document Scan">
            <Button
              type="link"
              icon={<PaperClipOutlined />}
              href={details.document_scan}
              target="_blank"
            >
              View Scan
            </Button>
          </Descriptions.Item>
        )}
        {details.document_photo && (
          <Descriptions.Item label="Document Photo">
            <Button
              type="link"
              icon={<PictureOutlined />}
              onClick={() => setImagePreview(details.document_photo!)}
            >
              View Photo
            </Button>
          </Descriptions.Item>
        )}
        {Object.keys(details.key_values || {}).length > 0 && (
          <Descriptions.Item label="Information">
            <List
              size="small"
              dataSource={Object.entries(details.key_values || {})}
              renderItem={([key, value]) => (
                <List.Item>
                  <Text strong>{key}:</Text> {value}
                </List.Item>
              )}
            />
          </Descriptions.Item>
        )}
      </>
    );
  };

  const renderOtherDetails = () => {
    return (
      <Descriptions.Item label="Additional Information">
        No additional fields for this evidence type.
      </Descriptions.Item>
    );
  };

  const renderAttachments = () => {
    if (!evidence || evidence.attachments.length === 0) return null;

    return (
      <>
        <Divider>Attachments</Divider>
        <List
          grid={{
            gutter: 16,
            xs: 1,
            sm: 2,
            md: 3,
          }}
          dataSource={evidence.attachments}
          renderItem={(attachment) => (
            <List.Item>
              <Card
                size="small"
                hoverable
                onClick={() => setImagePreview(attachment.file_url)}
                cover={
                  attachment.kind === "image" ? (
                    <Image
                      src={attachment.file_url}
                      alt={attachment.caption || "Attachment"}
                      style={{ height: 150, objectFit: "cover" }}
                      preview={false}
                    />
                  ) : (
                    <div
                      style={{
                        height: 150,
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        background: "#f5f5f5",
                      }}
                    >
                      <PaperClipOutlined style={{ fontSize: 48 }} />
                    </div>
                  )
                }
              >
                <Card.Meta
                  title={attachment.kind}
                  description={attachment.caption || "Click to view/download"}
                />
              </Card>
            </List.Item>
          )}
        />
      </>
    );
  };

  if (loading) {
    return (
      <Card>
        <Space direction="vertical" size={16} style={{ width: "100%" }}>
          <Skeleton active title={{ width: 260 }} paragraph={{ rows: 2 }} />
          <Skeleton active paragraph={{ rows: 8 }} />
        </Space>
      </Card>
    );
  }

  if (error || !evidence) {
    return (
      <Card>
        <Alert
          type="error"
          message="Error Loading Evidence"
          description={error || "Evidence not found"}
          showIcon
        />
        <div style={{ marginTop: 16 }}>
          <Button onClick={handleBack}>Back to Evidence List</Button>
        </div>
      </Card>
    );
  }

  return (
    <>
      <Card
        title={
          <Space>
            <Button icon={<ArrowLeftOutlined />} onClick={handleBack}>
              Back
            </Button>
            <Title level={screens.md ? 4 : 5} style={{ margin: 0 }}>
              Evidence Details
            </Title>
          </Space>
        }
        extra={
          <Tag color={getEvidenceTypeColor(evidence.evidence_type)}>
            {EvidenceTypeLabels[evidence.evidence_type]}
          </Tag>
        }
      >
        {error && (
          <Alert
            type="error"
            message="Error"
            description={error}
            showIcon
            style={{ marginBottom: 16 }}
          />
        )}

        <Descriptions
          bordered
          column={{ xxl: 2, xl: 2, lg: 2, md: 2, sm: 1, xs: 1 }}
        >
          <Descriptions.Item label="Title">
            <Text strong>{evidence.title}</Text>
          </Descriptions.Item>
          <Descriptions.Item label="Evidence ID">
            #{evidence.id}
          </Descriptions.Item>
          <Descriptions.Item label="Description" span={2}>
            {evidence.description || "No description"}
          </Descriptions.Item>
          <Descriptions.Item label="Case ID">
            Case #{evidence.case_id}
          </Descriptions.Item>
          <Descriptions.Item label="Recorded By">
            User #{evidence.recorded_by}
          </Descriptions.Item>
          <Descriptions.Item label="Created At">
            {dayjs(evidence.created_at).format("YYYY-MM-DD HH:mm:ss")}
          </Descriptions.Item>
          <Descriptions.Item label="Updated At">
            {dayjs(evidence.updated_at).format("YYYY-MM-DD HH:mm:ss")}
          </Descriptions.Item>
          {renderTypeSpecificDetails()}
        </Descriptions>

        {renderAttachments()}
      </Card>

      {/* Image Preview Modal */}
      <Modal
        open={!!imagePreview}
        onCancel={() => setImagePreview(null)}
        footer={null}
        width={screens.md ? 800 : "95%"}
      >
        <Image
          src={imagePreview || ""}
          alt="Preview"
          style={{ width: "100%" }}
          preview={false}
        />
      </Modal>
    </>
  );
}

// Get color for evidence type
const getEvidenceTypeColor = (type: EvidenceType): string => {
  switch (type) {
    case EvidenceType.TESTIMONY:
      return "blue";
    case EvidenceType.BIOLOGICAL:
      return "green";
    case EvidenceType.VEHICLE:
      return "orange";
    case EvidenceType.IDENTIFICATION:
      return "purple";
    case EvidenceType.OTHER:
      return "cyan";
    default:
      return "default";
  }
};
