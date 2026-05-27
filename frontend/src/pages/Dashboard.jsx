import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Statistic, Spin, Alert } from 'antd';
import {
  FileTextOutlined,
  FileSearchOutlined,
  SafetyOutlined,
  BarChartOutlined,
} from '@ant-design/icons';
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from 'recharts';
import { patentAPI } from '../services/api';

const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadStats();
  }, []);

  const loadStats = async () => {
    try {
      const data = await patentAPI.getStats();
      setStats(data);
    } catch (error) {
      console.error('Failed to load stats:', error);
    } finally {
      setLoading(false);
    }
  };

  const pieData = stats
    ? [
        { name: '专利', value: stats.patents_count || 0 },
        { name: '权利要求', value: stats.claims_count || 0 },
      ]
    : [];

  const COLORS = ['#1890ff', '#52c41a'];

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '50px' }}>
        <Spin size="large" />
      </div>
    );
  }

  return (
    <div>
      <h1 style={{ marginBottom: 24 }}>系统概览</h1>

      <Alert
        message="欢迎使用专利分析系统"
        description="本系统基于大模型和向量数据库技术，提供专利文本解析、权利要求抽取、语义向量化、侵权比对和智能检索功能。"
        type="info"
        showIcon
        style={{ marginBottom: 24 }}
      />

      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} lg={6}>
          <Card className="stat-card">
            <Statistic
              title="已入库专利"
              value={stats?.patents_count || 0}
              prefix={<FileTextOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card className="stat-card">
            <Statistic
              title="权利要求数"
              value={stats?.claims_count || 0}
              prefix={<FileSearchOutlined />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card className="stat-card">
            <Statistic
              title="文本向量"
              value={stats?.fulltext_count || 0}
              prefix={<BarChartOutlined />}
              valueStyle={{ color: '#722ed1' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card className="stat-card">
            <Statistic
              title="向量维度"
              value={384}
              suffix="维"
              prefix={<SafetyOutlined />}
              valueStyle={{ color: '#fa8c16' }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24} lg={12}>
          <Card title="数据分布">
            <div style={{ height: 300 }}>
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%"
                    cy="50%"
                    labelLine={false}
                    label={({ name, percent }) =>
                      `${name} ${(percent * 100).toFixed(0)}%`
                    }
                    outerRadius={100}
                    fill="#8884d8"
                    dataKey="value"
                  >
                    {pieData.map((entry, index) => (
                      <Cell
                        key={`cell-${index}`}
                        fill={COLORS[index % COLORS.length]}
                      />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card title="系统功能">
            <div style={{ padding: '16px 0' }}>
              <h4>核心模块</h4>
              <ul style={{ paddingLeft: 20, lineHeight: 2 }}>
                <li>PDF 文本解析 - 支持批量导入专利文档</li>
                <li>权利要求抽取 - 自动识别独立权利要求和从属权利要求</li>
                <li>语义向量化 - 基于 Sentence-Transformers 生成向量</li>
                <li>侵权比对 - 多专利相似度计算和风险评估</li>
                <li>智能检索 - 语义搜索相关专利和权利要求</li>
                <li>报告生成 - 自动生成分析报告</li>
              </ul>
            </div>
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default Dashboard;
