import React, { useState } from 'react';
import {
  Upload,
  Button,
  message,
  Card,
  List,
  Progress,
  Alert,
  Space,
  Typography,
} from 'antd';
import { InboxOutlined, UploadOutlined, CheckCircleOutlined, CloseCircleOutlined } from '@ant-design/icons';
import { patentAPI } from '../services/api';

const { Title, Text } = Typography;
const { Dragger } = Upload;

const UploadPage = () => {
  const [fileList, setFileList] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [uploadResults, setUploadResults] = useState([]);
  const [progress, setProgress] = useState(0);

  const handleUpload = async () => {
    if (fileList.length === 0) {
      message.warning('请先选择要上传的文件');
      return;
    }

    setUploading(true);
    setProgress(0);
    setUploadResults([]);

    try {
      const files = fileList.map((f) => f.originFileObj);
      setProgress(20);

      const result = await patentAPI.uploadPatents(files);
      setProgress(100);

      setUploadResults(result.results);

      const successCount = result.results.filter((r) => r.success).length;
      if (successCount === result.total) {
        message.success(`成功上传 ${successCount} 个专利文件`);
      } else {
        message.warning(`成功上传 ${successCount}/${result.total} 个文件`);
      }
    } catch (error) {
      message.error('上传失败: ' + (error.response?.data?.detail || error.message));
    } finally {
      setUploading(false);
    }
  };

  const uploadProps = {
    onRemove: (file) => {
      setFileList(fileList.filter((f) => f.uid !== file.uid));
    },
    beforeUpload: (file) => {
      if (!file.name.toLowerCase().endsWith('.pdf')) {
        message.error('只支持 PDF 文件');
        return false;
      }
      setFileList([...fileList, file]);
      return false;
    },
    fileList,
    accept: '.pdf',
    multiple: true,
  };

  return (
    <div>
      <Title level={2}>专利上传</Title>
      <p style={{ marginBottom: 24, color: '#666' }}>
        支持批量上传专利 PDF 文档，系统将自动解析文本、抽取权利要求并进行向量化存储
      </p>

      <Card style={{ marginBottom: 24 }}>
        <Dragger {...uploadProps} showUploadList={false} disabled={uploading}>
          <p className="ant-upload-drag-icon">
            <InboxOutlined />
          </p>
          <p className="ant-upload-text">点击或拖拽专利 PDF 文件到此区域上传</p>
          <p className="ant-upload-hint">支持批量上传，仅支持 PDF 格式</p>
        </Dragger>

        {fileList.length > 0 && (
          <div style={{ marginTop: 16 }}>
            <Title level={5}>已选择文件 ({fileList.length})</Title>
            <List
              size="small"
              dataSource={fileList}
              renderItem={(file) => (
                <List.Item>
                  <FileTextOutlined style={{ marginRight: 8, color: '#1890ff' }} />
                  {file.name}
                </List.Item>
              )}
            />
          </div>
        )}

        <div style={{ marginTop: 24, textAlign: 'center' }}>
          <Space>
            <Button
              type="primary"
              icon={<UploadOutlined />}
              onClick={handleUpload}
              loading={uploading}
              disabled={fileList.length === 0}
              size="large"
            >
              开始处理
            </Button>
            <Button onClick={() => setFileList([])} disabled={uploading}>
              清空列表
            </Button>
          </Space>
        </div>

        {uploading && (
          <div style={{ marginTop: 24 }}>
            <Progress percent={progress} status="active" />
            <Text type="secondary">正在处理专利文件，请稍候...</Text>
          </div>
        )}
      </Card>

      {uploadResults.length > 0 && (
        <Card title="处理结果">
          <List
            dataSource={uploadResults}
            renderItem={(result) => (
              <List.Item
                actions={[
                  result.success ? (
                    <Space>
                      <CheckCircleOutlined style={{ color: '#52c41a' }} />
                      <Text type="success">成功</Text>
                    </Space>
                  ) : (
                    <Space>
                      <CloseCircleOutlined style={{ color: '#ff4d4f' }} />
                      <Text type="danger">失败</Text>
                    </Space>
                  ),
                ]}
              >
                <List.Item.Meta
                  title={result.filename}
                  description={
                    result.success ? (
                      <Space>
                        <span>专利号: {result.patent_number || '-'}</span>
                        <span>权利要求: {result.total_claims} 项</span>
                        <span>独立权利要求: {result.independent_claims} 项</span>
                      </Space>
                    ) : (
                      <Text type="danger">{result.error}</Text>
                    )
                  }
                />
              </List.Item>
            )}
          />
        </Card>
      )}

      <Alert
        message="使用说明"
        description={
          <ul style={{ margin: 0, paddingLeft: 20 }}>
            <li>支持标准专利 PDF 文档自动解析</li>
            <li>系统自动识别并抽取权利要求内容</li>
            <li>使用 Sentence-Transformers 生成语义向量</li>
            <li>向量数据存储于 ChromaDB 向量数据库</li>
          </ul>
        }
        type="info"
        showIcon
        style={{ marginTop: 24 }}
      />
    </div>
  );
};

export default UploadPage;
