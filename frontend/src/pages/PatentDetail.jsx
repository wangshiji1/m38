import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Card,
  Descriptions,
  List,
  Spin,
  Button,
  Space,
  Tag,
  Typography,
  Alert,
} from 'antd';
import { ArrowLeftOutlined, BarChartOutlined } from '@ant-design/icons';
import { patentAPI } from '../services/api';

const { Title, Text } = Typography;

const PatentDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [patent, setPatent] = useState(null);
  const [claims, setClaims] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadPatentDetail();
  }, [id]);

  const loadPatentDetail = async () => {
    setLoading(true);
    try {
      const data = await patentAPI.getPatent(id);
      setPatent(data.patent);
      setClaims(data.claims || []);
    } catch (error) {
      console.error('Failed to load patent:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '50px' }}>
        <Spin size="large" />
      </div>
    );
  }

  if (!patent) {
    return (
      <Alert
        message="专利不存在"
        description="未找到该专利的详细信息"
        type="error"
      />
    );
  }

  const independentClaims = claims.filter(
    (c) => c.metadata?.type !== 'core_claims' && c.metadata?.claim_number
  );
  const coreClaims = claims.filter((c) => c.metadata?.type === 'core_claims');

  return (
    <div>
      <Space style={{ marginBottom: 24 }}>
        <Button icon={<ArrowLeftOutlined />} onClick={() => navigate('/patents')}>
          返回列表
        </Button>
        <Button
          type="primary"
          icon={<BarChartOutlined />}
          onClick={() => navigate('/comparison', { state: { patentId: id } })}
        >
          侵权比对
        </Button>
      </Space>

      <Title level={2}>专利详情</Title>

      <Card style={{ marginBottom: 24 }}>
        <Descriptions title="基本信息" bordered column={2}>
          <Descriptions.Item label="专利ID">
            <Tag color="blue">{id}</Tag>
          </Descriptions.Item>
          <Descriptions.Item label="专利号">
            {patent.metadata?.patent_number || '-'}
          </Descriptions.Item>
          <Descriptions.Item label="文件名" span={2}>
            {patent.metadata?.filename || '-'}
          </Descriptions.Item>
          <Descriptions.Item label="权利要求数量">
            {independentClaims.length} 项
          </Descriptions.Item>
          <Descriptions.Item label="核心权利要求">
            {coreClaims.length > 0 ? '已提取' : '未提取'}
          </Descriptions.Item>
        </Descriptions>
      </Card>

      <Card title="专利摘要" style={{ marginBottom: 24 }}>
        <Text>{patent.document || '无摘要信息'}</Text>
      </Card>

      <Card title="权利要求列表">
        {independentClaims.length > 0 ? (
          <List
            dataSource={independentClaims}
            renderItem={(claim, index) => (
              <List.Item key={claim.id}>
                <List.Item.Meta
                  title={
                    <Space>
                      <Tag color="geekblue">
                        权利要求 {claim.metadata?.claim_number || index + 1}
                      </Tag>
                    </Space>
                  }
                  description={claim.text}
                />
              </List.Item>
            )}
          />
        ) : (
          <Text type="secondary">暂无权利要求数据</Text>
        )}
      </Card>
    </div>
  );
};

export default PatentDetail;
