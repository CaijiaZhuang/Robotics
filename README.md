# Gemini Robotics ER Web Interface

基于 Google Gemini Robotics ER 模型的网页界面，用于机器人视觉任务，包括物体指向、检测、轨迹规划和图像分割。

## 功能特性

🎯 **物体指向** - 指向图片中的特定物体并标注
📦 **物体检测** - 检测并框选图片中的物体  
📍 **轨迹规划** - 规划物体移动的轨迹路径
✂️ **图像分割** - 分割图片中的物体并生成掩码
🤖 **抓取规划** - 规划机器人抓取物体的位置和角度

## 技术架构

- **前端**: HTML5 + CSS3 + JavaScript (原生)
- **后端**: Python Flask API
- **AI模型**: Google Gemini Robotics ER 1.5 Preview
- **图像处理**: PIL/Pillow
- **API客户端**: google-genai

## 快速开始

### 1. 环境准备

确保已安装 Python 3.8+ 和 pip：

```bash
python --version
pip --version
```

### 2. 克隆项目

```bash
git clone <repository-url>
cd gemini-robotics-er-web
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置 API Key

**重要说明**: 此应用需要使用真实的 Google Gemini Robotics ER API。

配置 API Key 的方法：

1. **修改代码中的 API Key（推荐）**:
   - 编辑 `api.py` 文件
   - 修改 `DEFAULT_API_KEY` 变量为你的 API Key
   
2. **通过网页界面输入**:
   - 在网页界面的 "API Key" 字段中输入你的 API Key

获取 API Key：
1. 访问 [Google AI Studio](https://aistudio.google.com/)
2. 创建新项目或选择现有项目
3. 获取 API Key

**地理位置要求**:
- Gemini Robotics ER API 目前仅在特定地区可用
- 如果遇到 "User location is not supported" 错误，可能需要：
  - 使用 VPN 连接到支持的地区
  - 在支持的地区服务器上运行应用
  - 联系 Google 确认 API 在您所在地区的可用性

### 5. 启动服务

```bash
python api.py
```

服务将在 `http://localhost:5000` 启动

### 6. 访问应用

打开浏览器，访问：`http://localhost:5000`

## 使用说明

### 基本操作

1. **上传图片**: 点击上传区域或拖拽图片文件
2. **选择任务类型**: 选择物体指向、检测、轨迹规划或分割
3. **输入提示词**: 描述你想要执行的任务
4. **开始分析**: 点击分析按钮，等待结果

### 提示词示例

#### 物体指向
```
Point to all fruits in the image
Point to the center of each person
Point to all red objects
```

#### 物体检测
```
Detect all objects on the table
Find all vehicles in the image
Return bounding boxes for kitchen utensils
```

#### 轨迹规划
```
Plan a path from the red ball to the blue cup
Create a trajectory to move the pen to the notebook
Plan a collision-free path around obstacles
```

#### 图像分割
```
Segment all fruits in the image
Create masks for all people
Segment the robot gripper and objects
```

### API 端点

#### `POST /api/analyze`
分析图片的主要端点

请求体：
```json
{
    "image": "data:image/jpeg;base64,/9j/4AAQSkZJRgABA...",
    "prompt": "Point to all objects in the image",
    "api_key": "your-api-key-optional",
    "temperature": 0.5
}
```

响应：
```json
{
    "success": true,
    "data": [
        {
            "point": [250, 300],
            "label": "apple"
        }
    ],
    "raw_response": "原始API响应",
    "processing_time": 2.34
}
```

#### `GET /api/health`
健康检查端点

#### `GET /api/templates`
获取预定义提示词模板

## 项目结构

```
gemini-robotics-er-web/
├── index.html              # 前端网页界面
├── api.py                  # Flask 后端API服务
├── requirements.txt        # Python依赖
├── README.md              # 项目说明
└── Copy_of_gemini_robotics_er.ipynb  # 原始Jupyter笔记本
```

## 开发说明

### 添加新任务类型

1. 在 `index.html` 中的 `promptTemplates` 对象添加新模板
2. 在 `api.py` 中的 `/api/templates` 端点添加对应配置
3. 更新前端任务选择器

### 自定义样式

修改 `index.html` 中的 CSS 样式部分，所有样式都在 `<style>` 标签内。

### API扩展

在 `api.py` 中添加新的路由和处理函数。

## 故障排除

### 常见问题

1. **API Key 错误**
   - 检查API Key是否正确
   - 确保API Key有足够的权限和配额

2. **依赖安装失败**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt --force-reinstall
   ```

3. **端口占用**
   ```bash
   # 查看端口使用情况
   lsof -i :5000
   # 或修改api.py中的端口号
   app.run(host='0.0.0.0', port=5001, debug=True)
   ```

4. **图片上传失败**
   - 检查图片格式（支持 JPG, PNG, GIF）
   - 确保图片大小合理（推荐小于10MB）

### 调试模式

启动时使用调试模式：
```bash
export FLASK_DEBUG=1
python api.py
```

## 性能优化

1. **图片预处理**: API会自动将图片调整到800px以提高处理速度
2. **缓存**: 考虑添加Redis缓存常用结果
3. **异步处理**: 对于批量处理，可以考虑异步队列

## 安全注意事项

1. **API Key保护**: 不要在公共代码中暴露API Key
2. **输入验证**: 确保图片和提示词的安全性
3. **CORS配置**: 生产环境中限制CORS域名

## 许可证

基于 Apache License 2.0，与原始 Gemini 代码保持一致。

## 贡献

欢迎提交 Issue 和 Pull Request！

## 联系

如有问题，请通过以下方式联系：
- 创建 GitHub Issue
- 发送邮件至项目维护者

---

🤖 **Powered by Google Gemini Robotics ER 1.5**
