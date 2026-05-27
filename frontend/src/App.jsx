import React, { useState } from 'react';
import { Layout, Menu, theme } from 'antd';
import {
  UploadOutlined,
  FileSearchOutlined,
  BarChartOutlined,
  SearchOutlined,
  FileTextOutlined,
  HomeOutlined
} from '@ant-design/icons';
import { Routes, Route, useNavigate, useLocation } from 'react-router-dom';
import Dashboard from './pages/Dashboard';
import Upload from './pages/Upload';
import Patents from './pages/Patents';
import Comparison from './pages/Comparison';
import Search from './pages/Search';
import Reports from './pages/Reports';
import PatentDetail from './pages/PatentDetail';

const { Header, Sider, Content } = Layout;

const App = () => {
  const {
    token: { colorBgContainer },
  } = theme.useToken();

  const navigate = useNavigate();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);

  const menuItems = [
    {
      key: '/',
      icon: <HomeOutlined />,
      label: '概览',
    },
    {
      key: '/upload',
      icon: <UploadOutlined />,
      label: '专利上传',
    },
    {
      key: '/patents',
      icon: <FileSearchOutlined />,
      label: '专利管理',
    },
    {
      key: '/comparison',
      icon: <BarChartOutlined />,
      label: '侵权比对',
    },
    {
      key: '/search',
      icon: <SearchOutlined />,
      label: '智能检索',
    },
    {
      key: '/reports',
      icon: <FileTextOutlined />,
      label: '分析报告',
    },
  ];

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider
        collapsible
        collapsed={collapsed}
        onCollapse={(value) => setCollapsed(value)}
        theme="dark"
      >
        <div className="logo">
          {collapsed ? '专利' : '专利分析系统'}
        </div>
        <Menu
          theme="dark"
          selectedKeys={[location.pathname]}
          mode="inline"
          items={menuItems}
          onClick={({ key }) => navigate(key)}
        />
      </Sider>
      <Layout>
        <Header style={{ padding: 0, background: colorBgContainer }} />
        <Content style={{ margin: '24px 16px', padding: 24, minHeight: 280 }}>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/upload" element={<Upload />} />
            <Route path="/patents" element={<Patents />} />
            <Route path="/patents/:id" element={<PatentDetail />} />
            <Route path="/comparison" element={<Comparison />} />
            <Route path="/search" element={<Search />} />
            <Route path="/reports" element={<Reports />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  );
};

export default App;
