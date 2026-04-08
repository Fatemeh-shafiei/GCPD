import { useMemo, useState } from "react";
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
  Grid,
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
  CheckCircleOutlined,
  SettingOutlined,
  GiftOutlined,
} from "@ant-design/icons";
import { useAuth } from "../store/authStore";
import { useLocation } from "react-router";
import {
  canAccessInterrogations,
  canReviewEvidence,
  isCoroner,
  isJudge,
} from "../types/roles";
import { hasPermission } from "../lib/permissions";

const { Header, Sider, Content } = Layout;
const { Text } = Typography;
const { useBreakpoint } = Grid;

const baseMenuItems = [
  {
    key: "/dashboard",
    icon: <DashboardOutlined />,
    label: "Dashboard",
  },
  {
    key: "/dashboard/cases",
    icon: <OrderedListOutlined />,
    label: "Cases",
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
  {
    key: "/dashboard/rewards",
    icon: <GiftOutlined />,
    label: "Rewards",
  },
];

// Dynamic menu items based on user role
const getRoleBasedMenuItems = (user: any) => {
  const items = [...baseMenuItems];
  const userRole = user?.main_role;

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

  if (canAccessInterrogations(userRole)) {
    items.push({
      key: "/dashboard/interrogations",
      icon: <CheckCircleOutlined />,
      label: "Interrogations",
    });
  }

  if (isJudge(userRole)) {
    items.push({
      key: "/dashboard/trials",
      icon: <CheckCircleOutlined />,
      label: "Trial Center",
    });
  }

  if (hasPermission(user, "accounts.view_user")) {
    items.push({
      key: "/dashboard/admin/users",
      icon: <UserOutlined />,
      label: "Admin: Users",
    });
  }
  if (hasPermission(user, "accounts.manage_role")) {
    items.push({
      key: "/dashboard/admin/roles",
      icon: <SettingOutlined />,
      label: "Admin: Roles",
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
  const screens = useBreakpoint();

  const currentMenuItems = getRoleBasedMenuItems(user);
  const selectedMenuKey = useMemo(() => {
    const matched = currentMenuItems.find((item) => {
      if (location.pathname === item.key) return true;
      return location.pathname.startsWith(`${item.key}/`);
    });
    return matched?.key ?? location.pathname;
  }, [currentMenuItems, location.pathname]);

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
        selectedKeys={[selectedMenuKey]}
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
        width={screens.sm ? 250 : "80vw"}
        styles={{
          body: { padding: 0 },
        }}
      >
        {sidebarContent}
      </Drawer>

      <Layout>
        <Header
          style={{
            padding: screens.md ? "0 16px" : "0 8px",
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
            margin: screens.md ? 16 : 8,
            padding: screens.md ? 24 : 12,
            borderRadius: 8,
          }}
        >
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  );
}
