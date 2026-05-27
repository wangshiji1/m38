import React, { useState, useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import {
  Card,
  Select,
  Button,
  Space,
  Typography,
  Spin,
  Table,
  Tag,
  Row,
  Col,
  Statistic,
  Alert,
  Modal,
  message,
} from 'antd';
import {
  BarChartOutlined,
  PlayCircleOutlined,
  FileTextOutlined,
  SafetyOutlined,
} from '@ant-design/icons';
import { patentAPI, analysisAPI, reportAPI } from '../services/api';

const { Title, Text } = Typography;
const { Option } = Select;

const Comparison = () => {
  const location = useLocation();
  const [patents, setPatents] = useState([]);
  const [targetPatent, setTargetPatent] = useState(
    location.state?.patentId || null
  );
  const [selectedPatents, setSelectedPatents] = useState([]);
  const [loading, setLoading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [result, setResult] = useState(null);
  const [reportModalVisible, setReportModalVisible] = useState(false);

  useEffect(() => {
    loadPatents();
  }, []);

  const loadPatents = async () => {
    setLoading(true);
    try {
      const data = await patentAPI.getPatents();
      setPatents(data.patents || []);
    } catch (error) {
      message.error('加载专利列表失败');
    } finally {
      setLoading(false);
    }
  };

  const handleAnalyze = async () => {
    if (!targetPatent) {
      message.warning('请选择目标专利');
      return;
    }

    setAnalyzing(true);
    setResult(null);

    try {
      const comparedIds =
        selectedPatents.length > 0 ? selectedPatents : null;
      const data = await analysisAPI.analyzeInfringement(
        targetPatent,
        comparedIds
      );
      setResult(data);
      message.success('分析完成');
    } catch (error) {
      message.error('分析失败: ' + (error.response?.data?.detail || error.message));
    } finally {
      setAnalyzing(false);
    }
  };

  const generateReport = async (format) => {
    if (!result) return;

    try {
      const report = await reportAPI.generateInfringementReport(result, format);
      message.success(`报告已生成: ${report.filename}`);
      setReportModalVisible(false);
    } catch (error) {
      message.error('生成报告失败');
    }
  };

  const getRiskColor = (level) => {
    switch (level) {
      case 'high':
        return 'red';
      case 'medium':
        return 'orange';
      default:
        return 'green';
    }
  };

  const getRiskText = (level) => {
    switch (level) {
      case 'high':
        return '高风险';
      case 'medium':
        return '中风险';
      default:
        return '低风险';
    }
  };

  const comparisonColumns = [
    {
      title: '对比专利',
      dataIndex: 'compared_patent',
      key: 'compared_patent',
      render: (text) => <Tag color="blue">{text}</Tag>,
    },
    {
      title: '整体相似度',
      dataIndex: 'overall_similarity',
      key: 'overall_similarity',
      render: (value) => (
        <Space>
          <div
            className="similarity-bar"
            style={{ width: 100, display: 'inline-block' }}
          >
            <div
              className={`similarity-bar-fill ${
                value > 0.7
                  ? 'similarity-high'
                  : value > 0.5
                  ? 'similarity-medium'
                  : 'similarity-low'
              }`}
              style={{ width: `${value * 100}%` }}
            />
          </div>
          <Text strong>{(value * 100).toFixed(1)}%</Text>
        </Space>
      ),
      sorter: (a, b) => a.overall_similarity - b.overall_similarity,
    },
    {
      title: '最高相似度',
      dataIndex: 'max_similarity',
      key: 'max_similarity',
      render: (value) => `${(value * 100).toFixed(1)}%`,
    },
    {
      title: '匹配权利要求数',
      dataIndex: 'total_matched_claims',
      key: 'total_matched_claims',
    },
    {
      title: '风险等级',
      dataIndex: 'risk_level',
      key: 'risk_level',
      render: (level) => (
        <Tag color={getRiskColor(level)}>{getRiskText(level)}</Tag>
      ),
    },
  ];

  const patentOptions = patents.map((p) => {
    const id = p.id.replace('patent_', '');
    return {
      value: id,
      label: `${id} - ${p.metadata?.filename || ''}`,
    };
  });

  return (
    <div>
      <Title level={2}>侵权比对分析</Title>
      <p style={{ marginBottom: 24, color: '#666' }}>
        选择目标专利和对比专利，系统将基于语义向量进行侵权风险评估
      </p>

      <Card style={{ marginBottom: 24 }}>
        <Row gutter={[16, 16]}>
          <Col xs={24} lg={12}>
            <div style={{ marginBottom: 8 }}>
              <Text strong>目标专利</Text>
            </div>
            <Select
              style={{ width: '100%' }}
              placeholder="选择要分析的目标专利"
              value={targetPatent}
              onChange={setTargetPatent}
              showSearch
              optionFilterProp="label"
              loading={loading}
            >
              {patentOptions.map((opt) => (
                <Option key={opt.value} value={opt.value}>
                  {opt.label}
                </Option>
              ))}
            </Select>
          </Col>
          <Col xs={24} lg={12}>
            <div style={{ marginBottom: 8 }}>
              <Text strong>对比专利（可选，留空则比对所有专利）</Text>
            </div>
            <Select
              mode="multiple"
              style={{ width: '100%' }}
              placeholder="选择对比专利"
              value={selectedPatents}
              onChange={setSelectedPatents}
              showSearch
              optionFilterProp="label"
              loading={loading}
            >
              {patentOptions.map((opt) => (
                <Option key={opt.value} value={opt.value}>
                  {opt.label}
                </Option>
              ))}
            </Select>
          </Col>
        </Row>

        <div style={{ marginTop: 24, textAlign: 'center' }}>
          <Button
            type="primary"
            size="large"
            icon={<PlayCircleOutlined />}
            onClick={handleAnalyze}
            loading={analyzing}
            disabled={!targetPatent}
          >
            开始侵权分析
          </Button>
        </div>
      </Card>

      {analyzing && (
        <div style={{ textAlign: 'center', padding: '50px' }}>
          <Spin size="large" tip="正在进行侵权比对分析..." />
        </div>
      )}

      {result && (
        <>
          <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
            <Col xs={24} sm={8}>
              <Card>
                <Statistic
                  title="分析专利数"
                  value={result.total_comparisons}
                  prefix={<FileTextOutlined />}
                />
              </Card>
            </Col>
            <Col xs={24} sm={8}>
              <Card>
                <Statistic
                  title="高风险专利"
                  value={result.high_risk_count}
                  valueStyle={{ color: '#ff4d4f' }}
                  prefix={<SafetyOutlined />}
                />
              </Card>
            </Col>
            <Col xs={24} sm={8}>
              <Card>
                <Statistic
                  title="整体风险"
                  value={getRiskText(result.risk_assessment?.overall_risk)}
                  valueStyle={{
                    color: getRiskColor(result.risk_assessment?.overall_risk),
                  }}
                  prefix={<BarChartOutlined />}
                />
              </Card>
            </Col>
          </Row>

          <Alert
            message="风险评估摘要"
            description={result.risk_assessment?.summary}
            type={
              result.risk_assessment?.overall_risk === 'high'
                ? 'error'
                : result.risk_assessment?.overall_risk === 'medium'
                ? 'warning'
                : 'success'
            }
            showIcon
            style={{ marginBottom: 24 }}
          />

          <Card
            title="比对结果详情"
            extra={
              <Button
                type="primary"
                onClick={() => setReportModalVisible(true)}
              >
                生成报告
              </Button>
            }
          >
            <Table
              columns={comparisonColumns}
              dataSource={result.comparisons}
              rowKey="compared_patent"
              pagination={{ pageSize: 10 }}
              expandable={{
                expandedRowRender: (record) => (
                  <div style={{ padding: '0 24px' }}>
                    <Text strong>匹配的权利要求：</Text>
                    <ul style={{ marginTop: 8 }}>
                      {record.matched_claims?.slice(0, 5).map((mc, idx) => (
                        <li key={idx} style={{ marginBottom: 8 }}>
                          <Text type="secondary">
                            目标权利要求 {mc.target_claim}:
                          </Text>
                          <br />
                          <Text>{mc.target_text}</Text>
                          <br />
                          <Text type="secondary">
                            匹配权利要求 {mc.matched_claim.claim_number}
                            (相似度: {(mc.similarity * 100).toFixed(1)}%):
                          </Text>
                          <br />
                          <Text>{mc.matched_claim.text}</Text>
                        </li>
                      ))}
                    </ul>
                  </div>
                ),
              }}
            />
          </Card>

          {result.risk_assessment?.recommendations && (
            <Card title="建议措施" style={{ marginTop: 24 }}>
              <ul>
                {result.risk_assessment.recommendations.map((rec, idx) => (
                  <li key={idx} style={{ marginBottom: 8 }}>
                    <Tag
                      color={
                        rec.priority === 'critical'
                          ? 'red'
                          : rec.priority === 'high'
                          ? 'orange'
                          : 'green'
                      }
                    >
                      {rec.priority.toUpperCase()}
                    </Tag>
                    <Text>{rec.recommendation}</Text>
                  </li>
                ))}
              </ul>
            </Card>
          )}
        </>
      )}

      <Modal
        title="生成分析报告"
        open={reportModalVisible}
        onCancel={() => setReportModalVisible(false)}
        footer={null}
      >
        <Space direction="vertical" style={{ width: '100%' }}>
          <Button
            block
            onClick={() => generateReport('json')}
          >
            导出 JSON 格式
          </Button>
          <Button
            block
            onClick={() => generateReport('html')}
          >
            导出 HTML 格式
          </Button>
          <Button
            block
            onClick={() => generateReport('markdown')}
          >
            导出 Markdown 格式
          </Button>
        </Space>
      </Modal>
    </div>
  );
};

export default Comparison;
