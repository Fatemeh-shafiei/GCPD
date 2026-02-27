import { useMemo } from "react";
import { Typography, Empty, Masonry } from "antd";
import { useAuth } from "../../store/authStore";
import { DASHBOARD_MODULES } from "../../features/dashboard/config";

const { Title, Paragraph } = Typography;

export default function DashboardPage() {
  const { user } = useAuth();

  const visibleModules = useMemo(() => {
    if (!user) return [];
    return DASHBOARD_MODULES.filter((module) => module.isVisible(user));
  }, [user]);

  if (!user) {
    return (
      <div>
        <Title level={3}>Dashboard</Title>
        <Paragraph>Please log in again to view your dashboard.</Paragraph>
      </div>
    );
  }

  return (
    <div>
      <Title level={3} style={{ marginBottom: 8 }}>
        Modular Dashboard
      </Title>
      <Paragraph type="secondary" style={{ marginBottom: 24 }}>
        Modules are shown based on your role and responsibilities in the
        department.
      </Paragraph>

      {visibleModules.length === 0 ? (
        <Empty description="No modules are available for your role yet." />
      ) : (
        <Masonry
          columns={{ xs: 1, md: 2, xl: 3 }}
          gutter={[16, 16]}
          items={visibleModules.map((module) => ({
            key: module.id,
            children: module.render({ user }),
            data: null
          }))}
        />
      )}
    </div>
  );
}

