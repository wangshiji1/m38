import React, { useState, useEffect } from 'react';
import {
  Table,
  Button,
  Space,
  Card,
  Modal,
  message,
  Input,
  Typography,
  Tag,
  Popconfirm,
} from 'antd';
import {
  EyeOutlined,
  DeleteOutlined,
  SearchOutlined,
  ReloadOutlined,
  FileSearchOutlined,
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { patentAPI } from '../services/api';

const { Title } = Typography;

const Patents = () => {
  const [patents, setPatents] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searchText, setSearchText] = useState('');
  const navigate = useNavigate();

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

  const handleDelete = async (patentId) => {
    try {
      await patentAPI.deletePatent(patentId);
      message.success('删除成功');
      loadPatents();
    } catch (error) {
      message.error('删除失败');
    }
  };

  const filteredPatents = patents.filter((p) =>
    p.id.toLowerCase().includes(searchText.toLowerCase()) ||
    p.snippet?.toLowerCase().includes(searchText.toLowerCase())
  );

  const columns = [
    {
      title: '专利ID',
      dataIndex: 'id',
      key: 'id',
      render: (text) => <Tag color="blue">{text.replace('patent_', '')}</Tag>,
    },
    {
      title: '专利号',
      dataIndex: ['metadata', 'patent_number'],
      key: 'patent_number',
      render: (text) => text || '-',
    },
    {
      title: '文件名',
      dataIndex: ['metadata', 'filename'],
      key: 'filename',
      render: (text) => text || '-',
    },
    {
      title: '摘要',
      dataIndex: 'snippet',
      key: 'snippet',
      ellipsis: true,
      width: '40%',
    },
    {
      title: '操作',
      key: 'actions',
      render: (_, record) => {
        const patentId = record.id.replace('patent_', '');
        return (
          <Space>
            <Button
              type="link"
              icon={<EyeOutlined />}
              onClick={() => navigate(`/patents/${patentId}`)}
            >
              查看
            </Button>
            <Popconfirm
              title="确定要删除这个专利吗？"
              onConfirm={() => handleDelete(patentId)}
              okText="确定"
              cancelText="取消"
            >
              <Button type="link" danger icon={<DeleteOutlined />}>
                删除
              </Button>
            </Popconfirm>
          </Space>
        );
      },
    },
  ];

  return (
    <div>
      <Title level={2}>专利管理</Title>
      <p style={{ marginBottom: 24, color: '#666' }}>
        查看和管理已入库的专利文档，支持查看详情和删除操作
      </p>

      <Card>
        <Space style={{ marginBottom: 16 }}>
          <Input
            placeholder="搜索专利..."
            prefix={<SearchOutlined />}
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            style={{ width: 300 }}
          />
          <Button icon={<ReloadOutlined />} onClick={loadPatents}>
            刷新
          </Button>
        </Space>

        <Table
          columns={columns}
          dataSource={filteredPatents}
          rowKey="id"
          loading={loading}
          pagination={{
            pageSize: 10,
            showSizeChanger: true,
            showTotal: (total) => `共 ${total} 条记录`,
          }}
        />
      </Card>
    </div>
  );
};

export default Patents;
