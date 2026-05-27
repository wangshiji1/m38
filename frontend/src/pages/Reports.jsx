import React, { useState, useEffect } from 'react';
import {
  Card,
  Table,
  Button,
  Space,
  Typography,
  Tag,
  message,
  Modal,
  Empty,
} from 'antd';
import {
  FileTextOutlined,
  DownloadOutlined,
  EyeOutlined,
  ReloadOutlined,
} from '@ant-design/icons';
import { reportAPI } from '../services/api';

const { Title, Text } = Typography;

const Reports = () => {
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(false);
  const [previewVisible, setPreviewVisible] = useState(false);
  const [previewContent, setPreviewContent] = useState(null);

  useEffect(() => {
    loadReports();
  }, []);

  const loadReports = async () => {
    setLoading(true);
    try {
      const data = await reportAPI.listReports();
      setReports(data.reports || []);
    } catch (error) {
      message.error('加载报告列表失败');
    } finally {
      setLoading(false);
    }
  };

  const handlePreview = async (filename) => {
    try {
      const report = await reportAPI.getReport(filename);
      setPreviewContent(report);
      setPreviewVisible(true);
    } catch (error) {
      message.error('加载报告内容失败');
    }
  };

  const handleDownload = async (filename) => {
    try {
      const blob = await reportAPI.downloadReport(filename);
      const url = window.URL.createObjectURL(new Blob([blob]));
      const link = document.createElement('a');
      link.href = url;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
      message.success('下载成功');
    } catch (error) {
      message.error('下载失败');
    }
  };

  const formatFileSize = (bytes) => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  };

  const columns = [
    {
      title: '文件名',
      dataIndex: 'filename',
      key: 'filename',
      render: (text, record) => (
        <Space>
          <FileTextOutlined />
          <Text>{text}</Text>
        </Space>
      ),
    },
    {
      title: '类型',
      dataIndex: 'type',
      key: 'type',
      render: (type) => (
        <Tag color={type === 'infringement' ? 'red' : 'blue'}>
          {type === 'infringement' ? '侵权分析' : '比对报告'}
        </Tag>
      ),
    },
    {
      title: '大小',
      dataIndex: 'size',
      key: 'size',
      render: formatFileSize,
    },
    {
      title: '修改时间',
      dataIndex: 'modified',
      key: 'modified',
      render: (time) => new Date(time).toLocaleString(),
    },
    {
      title: '操作',
      key: 'actions',
      render: (_, record) => (
        <Space>
          <Button
            type="link"
            icon={<EyeOutlined />}
            onClick={() => handlePreview(record.filename)}
          >
            预览
          </Button>
          <Button
            type="link"
            icon={<DownloadOutlined />}
            onClick={() => handleDownload(record.filename)}
          >
            下载
          </Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Title level={2}>分析报告</Title>
      <p style={{ marginBottom: 24, color: '#666' }}>
        查看和下载已生成的专利分析报告
      </p>

      <Card>
        <Space style={{ marginBottom: 16 }}>
          <Button icon={<ReloadOutlined />} onClick={loadReports}>
            刷新
          </Button>
        </Space>

        {reports.length === 0 ? (
          <Empty description="暂无报告，请先在侵权比对页面生成报告" />
        ) : (
          <Table
            columns={columns}
            dataSource={reports}
            rowKey="filename"
            loading={loading}
            pagination={{
              pageSize: 10,
              showTotal: (total) => `共 ${total} 个报告`,
            }}
          />
        )}
      </Card>

      <Modal
        title="报告预览"
        open={previewVisible}
        onCancel={() => setPreviewVisible(false)}
        width={800}
        footer={null}
      >
        {previewContent && (
          <div>
            {previewContent.format === 'json' ? (
              <pre
                style={{
                  maxHeight: '60vh',
                  overflow: 'auto',
                  backgroundColor: '#f5f5f5',
                  padding: 16,
                  borderRadius: 4,
                }}
              >
                {previewContent.content}
              </pre>
            ) : previewContent.format === 'html' ? (
              <iframe
                srcDoc={previewContent.content}
                style={{ width: '100%', height: '60vh', border: 'none' }}
                title="Report Preview"
              />
            ) : (
              <pre
                style={{
                  maxHeight: '60vh',
                  overflow: 'auto',
                  whiteSpace: 'pre-wrap',
                }}
              >
                {previewContent.content}
              </pre>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
};

export default Reports;
