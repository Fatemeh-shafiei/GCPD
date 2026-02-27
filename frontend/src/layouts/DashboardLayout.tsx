import { useState } from "react";
import { Outlet, useNavigate } from "react-router";
import {
  Layout,
  Menu,
  Button,
  Avatar,
  Dropdown,
  Space,
  Typography,
  Drawer,
} from "antd";
import {
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  DashboardOutlined,
  UserOutlined,
  LogoutOutlined,
  FileTextOutlined,
  OrderedListOutlined,
  ExperimentOutlined,
  SettingOutlined,
} from "@ant-design/icons";
import { useAuth } from "../store/authStore";
import { useLocation } from "react-router";
import { canReviewEvidence, isCoroner, isDetective } from "../types/roles";

const { Header, Sider, Content } = Layout;
const { Text } = Typography;

const menuItems = [
  {
    key: "/dashboard",
    icon: <DashboardOutlined />,
    label: "Dashboard",
  },
  {
    key: "/dashboard/complaints/file",
    icon: <FileTextOutlined />,
    label: "File Complaint",
  },
  {
    key: "/dashboard/complaints",
    icon: <OrderedListOutlined />,
    label: "My Complaints",
  },
  {
    key: "/dashboard/intense-pursuit",
    icon: <OrderedListOutlined />,
    label: "Intensive Pursuit",
  },
];

function normalizeRole(role: unknown): string {
  return String(role ?? "").trim().toLowerCase();
}

// Dynamic menu items based on user role
const getRoleBasedMenuItems = (userRole: any) => {
  const items = [...menuItems];
  const normalizedRole = normalizeRole(userRole);

  // Add evidence menu for users who can review evidence
  // Note: This would typically link to a cases list, but for now we'll add it conditionally
  if (canReviewEvidence(userRole)) {
    // In a real app, this would link to a cases list page
    // For now, we're just enabling the evidence routes
  }

  // Add coroner-specific menu
  if (isCoroner(userRole)) {
    items.push({
      key: "/dashboard/coroner/evidence",
      icon: <ExperimentOutlined />,
      label: "Biological Evidence Review",
    });
  }

  if (isDetective(userRole)) {
    items.push({
      key: "/dashboard/boards",
      icon: <DashboardOutlined />,
      label: "Detective Boards",
    });
  }

  if (
    normalizedRole.includes("chief") ||
    normalizedRole.includes("captain")
  ) {
    items.push({
      key: "/dashboard/admin",
      icon: <SettingOutlined />,
      label: "Admin Panel",
    });
  }

  return items;
};

export default function DashboardLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const currentMenuItems = getRoleBasedMenuItems(user?.main_role);

  const handleMenuClick = ({ key }: { key: string }) => {
    navigate(key);
    setDrawerOpen(false);
  };

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  const userMenuItems = [
    {
      key: "logout",
      icon: <LogoutOutlined />,
      label: "Logout",
      onClick: handleLogout,
    },
  ];

  const sidebarContent = (
    <div style={{ display: "flex", flexDirection: "column", height: "100%" }}>
      <div className="h-16 flex items-center px-6">
        {!collapsed && (
          <Text strong style={{ fontSize: 16 }}>
            GCPD
          </Text>
        )}
      </div>
      <Menu
        className="bg-transparent border-0"
        mode="inline"
        selectedKeys={[location.pathname]}
        items={currentMenuItems}
        onClick={handleMenuClick}
      />
    </div>
  );

  return (
    <Layout style={{ minHeight: "100vh" }} hasSider>
      <Sider
        trigger={null}
        collapsible
        collapsed={collapsed}
        breakpoint="lg"
        collapsedWidth={80}
        width={250}
        className="max-lg:hidden"
      >
        {sidebarContent}
      </Sider>

      <Drawer
        placement="left"
        onClose={() => setDrawerOpen(false)}
        open={drawerOpen}
        size={250}
        styles={{
          body: { padding: 0 },
        }}
      >
        {sidebarContent}
      </Drawer>

      <Layout>
        <Header
          style={{
            padding: "0 16px",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            boxShadow: "0 1px 4px rgba(0,0,0,0.1)",
          }}
        >
          <Space>
            <Button
              type="text"
              icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
              onClick={() => setCollapsed(!collapsed)}
              className="max-lg:hidden"
            />
            <Button
              type="text"
              icon={<MenuUnfoldOutlined />}
              onClick={() => setDrawerOpen(true)}
              className="lg:hidden"
              style={{ fontSize: 16 }}
            />
          </Space>

          <Dropdown menu={{ items: userMenuItems }} placement="bottomRight">
            <Space className="cursor-pointer" style={{ cursor: "pointer" }}>
              <Avatar icon={<UserOutlined />} />
              <div className="hidden sm:block *:leading-normal">
                <div>
                  <Text strong style={{ fontSize: 14 }}>
                    {user?.first_name} {user?.last_name}
                  </Text>
                </div>
                <div>
                  <Text type="secondary" style={{ fontSize: 12 }}>
                    {user?.email}
                  </Text>
                </div>
              </div>
            </Space>
          </Dropdown>
        </Header>

        <Content
          style={{
            margin: 16,
            padding: 24,
            borderRadius: 8,
          }}
        >
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  );
}
