import React, { useState } from 'react';
import {
  Card,
  Input,
  Button,
  Space,
  Typography,
  List,
  Tag,
  Tabs,
  Spin,
  Empty,
} from 'antd';
import { SearchOutlined, FileSearchOutlined } from '@ant-design/icons';
import { analysisAPI } from '../services/api';

const { Title, Text } = Typography;
const { TabPane } = Tabs;

const Search = () => {
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(null);
  const [searchType, setSearchType] = useState('all');

  const handleSearch = async () => {
    if (!query.trim()) {
      return;
    }

    setLoading(true);
    setResults(null);

    try {
      const data = await analysisAPI.semanticSearch(query, 10, searchType);
      setResults(data);
    } catch (error) {
      console.error('Search failed:', error);
    } finally {
      setLoading(false);
    }
  };

  const renderSimilarityBar = (similarity) => {
    const colorClass =
      similarity > 0.7
        ? 'similarity-high'
        : similarity > 0.5
        ? 'similarity-medium'
        : 'similarity-low';

    return (
      <Space>
        <div className="similarity-bar" style={{ width: 100 }}>
          <div
            className={`similarity-bar-fill ${colorClass}`}
            style={{ width: `${similarity * 100}%` }}
          />
        </div>
        <Text strong>{(similarity * 100).toFixed(1)}%</Text>
      </Space>
    );
  };

  const renderResults = (items, type) => {
    if (!items || items.length === 0) {
      return <Empty description={`未找到相关${type}`} />;
    }

    return (
      <List
        dataSource={items}
        renderItem={(item) => (
          <List.Item className="search-result-item">
            <List.Item.Meta
              title={
                <Space>
                  <Tag color="blue">
                    {item.metadata?.patent_number || item.id}
                  </Tag>
                  {renderSimilarityBar(item.similarity || 0)}
                </Space>
              }
              description={
                <div>
                  <Text type="secondary">
                    {item.metadata?.filename || ''}
                  </Text>
                  <div style={{ marginTop: 8 }}>
                    <Text>{item.document?.slice(0, 200)}...</Text>
                  </div>
                </div>
              }
            />
          </List.Item>
        )}
      />
    );
  };

  return (
    <div>
      <Title level={2}>智能检索</Title>
      <p style={{ marginBottom: 24, color: '#666' }}>
        基于语义向量的智能检索，支持搜索相关专利和权利要求
      </p>

      <Card style={{ marginBottom: 24 }}>
        <Space.Compact style={{ width: '100%' }}>
          <Input
            size="large"
            placeholder="输入搜索关键词或技术描述..."
            prefix={<SearchOutlined />}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onPressEnter={handleSearch}
          />
          <Button
            type="primary"
            size="large"
            icon={<SearchOutlined />}
            onClick={handleSearch}
            loading={loading}
          >
            搜索
          </Button>
        </Space.Compact>

        <Space style={{ marginTop: 16 }}>
          <Text type="secondary">搜索类型：</Text>
          <Button.Group>
            <Button
              type={searchType === 'all' ? 'primary' : 'default'}
              onClick={() => setSearchType('all')}
            >
              全部
            </Button>
            <Button
              type={searchType === 'patents' ? 'primary' : 'default'}
              onClick={() => setSearchType('patents')}
            >
              专利
            </Button>
            <Button
              type={searchType === 'claims' ? 'primary' : 'default'}
              onClick={() => setSearchType('claims')}
            >
              权利要求
            </Button>
          </Button.Group>
        </Space>
      </Card>

      {loading && (
        <div style={{ textAlign: 'center', padding: '50px' }}>
          <Spin size="large" tip="正在搜索..." />
        </div>
      )}

      {results && !loading && (
        <Card title="搜索结果">
          <Tabs defaultActiveKey="patents">
            {results.patents && searchType !== 'claims' && (
              <TabPane
                tab={`专利 (${results.patents.length})`}
                key="patents"
              >
                {renderResults(results.patents, '专利')}
              </TabPane>
            )}
            {results.claims && searchType !== 'patents' && (
              <TabPane
                tab={`权利要求 (${results.claims.length})`}
                key="claims"
              >
                {renderResults(results.claims, '权利要求')}
              </TabPane>
            )}
          </Tabs>
        </Card>
      )}
    </div>
  );
};

export default Search;
