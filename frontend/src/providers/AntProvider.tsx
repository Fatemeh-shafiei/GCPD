import { ConfigProvider, App as AntdApp, theme } from "antd";
import { useEffect } from "react";

function BodyColor() {
  const { token } = theme.useToken();

  useEffect(() => {
    document.body.style.backgroundColor = token.colorBgBase;
  }, [token.colorBgBase]);

  return null;
}

export default function AntProvider({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <ConfigProvider
      theme={{
        algorithm: [theme.darkAlgorithm],
        token: {
          wireframe: true,
          borderRadius: 4,
          colorBgBase: "#000",
          colorTextBase: "#d6d6d6",
          colorPrimary: "#359BB7",
          colorLink: "#359BB7",
          colorInfo: "#1677FF",
        },
      }}
    >
      <AntdApp>
        <BodyColor />
        {children}
      </AntdApp>
    </ConfigProvider>
  );
}
