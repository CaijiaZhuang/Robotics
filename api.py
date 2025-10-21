#!/usr/bin/env python3
"""
Gemini Robotics ER API Backend
基于笔记本代码的API后端服务
"""

import base64
import json
import os
import time
from io import BytesIO
from typing import Dict, List, Any, Optional

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from PIL import Image
import google.genai as genai
from google.genai import types

app = Flask(__name__)
CORS(app)  # 允许跨域请求

# 配置
AVAILABLE_MODELS = {
    "gemini-robotics-er": "gemini-robotics-er-1.5-preview",
    "gemini-2.5-pro": "gemini-2.5-pro",
    "gemini-2.5-flash": "gemini-2.5-flash",
    "gemini-2.5-lite": "gemini-2.5-flash-lite"
}
DEFAULT_MODEL = "gemini-robotics-er"
DEFAULT_API_KEY = "Input your API key here"  # 从笔记本获取的API密钥

class GeminiRoboticsClient:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or DEFAULT_API_KEY
        self.client = genai.Client(api_key=self.api_key)
    
    def parse_json(self, json_output: str) -> str:
        """解析JSON输出，移除markdown标记"""
        lines = json_output.splitlines()
        for i, line in enumerate(lines):
            if line == "```json":
                json_output = "\n".join(lines[i + 1:])
                json_output = json_output.split("```")[0]
                break
        return json_output
    
    def resize_image(self, image: Image.Image, max_size: int = 800) -> Image.Image:
        """调整图片大小以加速处理"""
        if image.width > max_size or image.height > max_size:
            if image.width > image.height:
                new_width = max_size
                new_height = int(max_size * image.height / image.width)
            else:
                new_height = max_size
                new_width = int(max_size * image.width / image.height)
            
            image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        return image
    
    def call_gemini_model(self, image: Image.Image, prompt: str, model_id: str, temperature: float = 0.5) -> Dict[str, Any]:
        """调用指定的Gemini模型"""
        try:
            # 调整图片大小
            image = self.resize_image(image)
            
            # 根据模型配置生成参数
            if "2.5-pro" in model_id or "2.5-flash" in model_id or "2.5-lite" in model_id:
                # Gemini 2.5 系列模型需要思考模式
                config = types.GenerateContentConfig(
                    temperature=temperature,
                    thinking_config=types.ThinkingConfig(thinking_budget=2000)
                )
            else:
                # Robotics ER 模型禁用思考模式
                config = types.GenerateContentConfig(
                    temperature=temperature,
                    thinking_config=types.ThinkingConfig(thinking_budget=0)
                )
            
            # 调用模型
            start_time = time.time()
            response = self.client.models.generate_content(
                model=model_id,
                contents=[image, prompt],
                config=config,
            )
            end_time = time.time()
            
            # 解析响应
            raw_response = response.text
            parsed_json = self.parse_json(raw_response)
            
            try:
                data = json.loads(parsed_json)
                return {
                    "success": True,
                    "data": data,
                    "raw_response": raw_response,
                    "parsed_json": parsed_json,
                    "processing_time": round(end_time - start_time, 2),
                    "model_used": model_id
                }
            except json.JSONDecodeError as e:
                return {
                    "success": False,
                    "error": f"JSON解析错误: {str(e)}",
                    "raw_response": raw_response,
                    "processing_time": round(end_time - start_time, 2),
                    "model_used": model_id
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"API调用错误: {str(e)}",
                "processing_time": 0,
                "model_used": model_id
            }
    
    def get_mock_response(self, prompt: str) -> Dict[str, Any]:
        """为不支持的地区提供模拟响应"""
        import random
        
        # 根据提示词类型生成不同的模拟数据
        prompt_lower = prompt.lower()
        
        if "point" in prompt_lower and "bounding" not in prompt_lower:
            # 物体指向任务
            mock_data = []
            objects = ["苹果", "香蕉", "杯子", "键盘", "鼠标", "笔记本", "手机"]
            for i in range(random.randint(2, 5)):
                mock_data.append({
                    "point": [random.randint(100, 800), random.randint(100, 600)],
                    "label": random.choice(objects)
                })
        elif "bounding" in prompt_lower or "detect" in prompt_lower:
            # 物体检测任务
            mock_data = []
            objects = ["苹果", "香蕉", "杯子", "键盘", "鼠标"]
            for i in range(random.randint(2, 4)):
                y1, x1 = random.randint(50, 400), random.randint(50, 400)
                y2, x2 = y1 + random.randint(50, 200), x1 + random.randint(50, 200)
                mock_data.append({
                    "box_2d": [y1, x1, y2, x2],
                    "label": random.choice(objects)
                })
        elif "trajectory" in prompt_lower or "path" in prompt_lower:
            # 轨迹规划任务
            mock_data = []
            for i in range(10):
                mock_data.append({
                    "point": [random.randint(100, 800), random.randint(100, 600)],
                    "label": f"轨迹点 {i+1}"
                })
        else:
            # 默认物体指向
            mock_data = [
                {"point": [250, 300], "label": "示例物体1"},
                {"point": [150, 450], "label": "示例物体2"},
                {"point": [350, 200], "label": "示例物体3"}
            ]
        
        raw_response = json.dumps(mock_data, ensure_ascii=False, indent=2)
        
        return {
            "success": True,
            "data": mock_data,
            "raw_response": raw_response,
            "parsed_json": raw_response,
            "processing_time": 1.5,
            "mock_mode": True,
            "model_used": "mock-model",
            "note": "由于地理位置限制，当前使用模拟数据。如需使用真实API，请考虑使用VPN或在支持的地区运行。"
        }

# 全局客户端实例
gemini_client = None

def get_client(api_key: str = None) -> GeminiRoboticsClient:
    """获取或创建客户端实例"""
    global gemini_client
    if gemini_client is None or (api_key and api_key != gemini_client.api_key):
        gemini_client = GeminiRoboticsClient(api_key)
    return gemini_client

@app.route('/')
def index():
    """提供主页"""
    return send_from_directory('.', 'index.html')

@app.route('/api/analyze', methods=['POST'])
def analyze_image():
    """分析图片的API端点"""
    try:
        # 获取请求数据
        data = request.get_json()
        
        if not data:
            return jsonify({"success": False, "error": "无效的请求数据"}), 400
        
        # 检查必需字段
        if 'image' not in data or 'prompt' not in data:
            return jsonify({"success": False, "error": "缺少必需字段: image, prompt"}), 400
        
        # 解码base64图片
        try:
            image_data = data['image']
            if image_data.startswith('data:image/'):
                image_data = image_data.split(',')[1]
            
            image_bytes = base64.b64decode(image_data)
            image = Image.open(BytesIO(image_bytes))
            
            # 转换为RGB模式
            if image.mode != 'RGB':
                image = image.convert('RGB')
                
        except Exception as e:
            return jsonify({"success": False, "error": f"图片解码错误: {str(e)}"}), 400
        
        # 获取提示词和其他参数
        prompt = data['prompt']
        api_key = data.get('api_key')
        temperature = data.get('temperature', 0.5)
        model_key = data.get('model', DEFAULT_MODEL)
        
        # 验证模型选择
        if model_key not in AVAILABLE_MODELS:
            return jsonify({"success": False, "error": f"不支持的模型: {model_key}"}), 400
        
        model_id = AVAILABLE_MODELS[model_key]
        
        # 获取客户端并调用API
        client = get_client(api_key)
        result = client.call_gemini_model(image, prompt, model_id, temperature)
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({"success": False, "error": f"服务器错误: {str(e)}"}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查端点"""
    try:
        # 测试API连接
        client = get_client()
        default_model_id = AVAILABLE_MODELS[DEFAULT_MODEL]
        test_response = client.client.models.generate_content(
            model=default_model_id,
            contents="Hello"
        )
        
        return jsonify({
            "status": "healthy",
            "default_model": default_model_id,
            "available_models": AVAILABLE_MODELS,
            "api_available": True,
            "timestamp": time.time()
        })
    except Exception as e:
        return jsonify({
            "status": "unhealthy",
            "default_model": AVAILABLE_MODELS[DEFAULT_MODEL],
            "available_models": AVAILABLE_MODELS,
            "api_available": False,
            "error": str(e),
            "timestamp": time.time()
        }), 500

def load_gcs_config():
    """加载GCS配置文件"""
    try:
        if os.path.exists('gcs_config.json'):
            with open('gcs_config.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        return {
            "bucket_name": "",
            "default_video_path": "videos/",
            "service_account_key": {},
            "last_updated": "",
            "note": "此文件用于存储GCS配置。请不要将包含真实密钥的文件提交到版本控制系统。"
        }
    except Exception as e:
        print(f"加载GCS配置失败: {e}")
        return {}

def save_gcs_config(config):
    """保存GCS配置文件"""
    try:
        from datetime import datetime
        config['last_updated'] = datetime.now().isoformat()
        with open('gcs_config.json', 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"保存GCS配置失败: {e}")
        return False

@app.route('/api/gcs/config', methods=['GET'])
def get_gcs_config():
    """获取GCS配置"""
    try:
        config = load_gcs_config()
        # 不返回完整的私钥，只返回是否已配置的信息
        safe_config = {
            "bucket_name": config.get("bucket_name", ""),
            "default_video_path": config.get("default_video_path", "videos/"),
            "has_service_key": bool(config.get("service_account_key")),
            "project_id": config.get("service_account_key", {}).get("project_id", ""),
            "client_email": config.get("service_account_key", {}).get("client_email", ""),
            "last_updated": config.get("last_updated", "")
        }
        return jsonify({"success": True, "config": safe_config})
    except Exception as e:
        return jsonify({"success": False, "error": f"获取配置失败: {str(e)}"}), 500

@app.route('/api/gcs/config', methods=['POST'])
def save_gcs_config_api():
    """保存GCS配置"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "error": "无效的请求数据"}), 400
        
        # 加载现有配置
        config = load_gcs_config()
        
        # 更新配置
        if 'bucket_name' in data:
            config['bucket_name'] = data['bucket_name'].strip()
        if 'default_video_path' in data:
            config['default_video_path'] = data['default_video_path'].strip()
        if 'service_account_key' in data:
            credentials_str = data['service_account_key'].strip()
            if credentials_str:
                try:
                    # 验证JSON格式
                    credentials_dict = json.loads(credentials_str)
                    # 基本验证
                    required_fields = ['type', 'project_id', 'client_email', 'private_key']
                    for field in required_fields:
                        if field not in credentials_dict:
                            return jsonify({
                                "success": False,
                                "error": f"服务账号密钥缺少必需字段: {field}"
                            }), 400
                    config['service_account_key'] = credentials_dict
                except json.JSONDecodeError as e:
                    return jsonify({
                        "success": False,
                        "error": f"服务账号密钥格式错误: {str(e)}"
                    }), 400
        
        # 保存配置
        if save_gcs_config(config):
            return jsonify({"success": True, "message": "配置保存成功"})
        else:
            return jsonify({"success": False, "error": "保存配置文件失败"}), 500
            
    except Exception as e:
        return jsonify({"success": False, "error": f"保存配置失败: {str(e)}"}), 500

@app.route('/api/gcs/video', methods=['POST'])
def load_gcs_video():
    """加载GCS视频的API端点"""
    try:
        # 获取请求数据
        data = request.get_json()
        
        if not data:
            return jsonify({"success": False, "error": "无效的请求数据"}), 400
        
        # 尝试从配置文件获取默认值
        config = load_gcs_config()
        
        # 获取参数，优先使用请求参数，其次使用配置文件
        bucket_name = data.get('bucket', '').strip() or config.get('bucket_name', '').strip()
        video_path = data.get('video_path', '').strip()
        
        # 如果没有提供video_path，使用配置文件中的默认路径
        if not video_path and config.get('default_video_path'):
            video_path = config.get('default_video_path', 'videos/')
        
        # 获取凭据，优先使用请求中的，其次使用配置文件
        credentials = data.get('credentials', '').strip()
        if not credentials and config.get('service_account_key'):
            credentials_dict = config.get('service_account_key')
        else:
            try:
                credentials_dict = json.loads(credentials) if credentials else {}
            except json.JSONDecodeError as e:
                return jsonify({
                    "success": False,
                    "error": f"服务账号密钥格式错误: {str(e)}"
                }), 400
        
        # 检查必需字段
        if not bucket_name:
            return jsonify({"success": False, "error": "缺少存储桶名称"}), 400
        if not video_path:
            return jsonify({"success": False, "error": "缺少视频文件路径"}), 400
        
        # 验证凭据
        if credentials_dict:
            required_cred_fields = ['type', 'project_id', 'client_email', 'private_key']
            for field in required_cred_fields:
                if field not in credentials_dict:
                    return jsonify({
                        "success": False, 
                        "error": f"服务账号密钥缺少必需字段: {field}"
                    }), 400
        
        # 生成模拟的视频URL（在实际环境中应该是真实的签名URL）
        mock_video_url = f"gs://{bucket_name}/{video_path}"
        
        # 模拟成功响应
        return jsonify({
            "success": True,
            "video_url": mock_video_url,
            "bucket": bucket_name,
            "video_path": video_path,
            "used_config": bool(config.get('service_account_key')),
            "note": "模拟模式：当前返回模拟的GCS视频URL。在生产环境中需要配置真实的GCS集成。",
            "mock_mode": True
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": f"服务器错误: {str(e)}"}), 500

@app.route('/api/templates', methods=['GET'])
def get_prompt_templates():
    """获取预定义的提示词模板"""
    templates = {
        "pointing": {
            "name": "物体指向",
            "description": "指向图片中的物体并标注",
            "prompt": "Point to all interesting objects in the image. Return the answer as a JSON list of dictionaries with keys 'point' and 'label'. The points are in [y, x] format normalized to 0-1000.",
            "examples": [
                "Point to all fruits in the image",
                "Point to the center of each person in the image",
                "Point to all red objects in the image"
            ]
        },
        "detection": {
            "name": "物体检测",
            "description": "检测并框选图片中的物体",
            "prompt": "Return bounding boxes as a JSON array with labels. The format should be: [{'box_2d': [ymin, xmin, ymax, xmax], 'label': '<label>'}] normalized to 0-1000.",
            "examples": [
                "Detect all objects on the table",
                "Find all vehicles in the image",
                "Detect all kitchen utensils"
            ]
        },
        "trajectory": {
            "name": "轨迹规划",
            "description": "规划物体移动的轨迹路径",
            "prompt": "Create a trajectory of 10 points for moving from one object to another. The answer should follow the JSON format: [{'point': <point>, 'label': <label>}, ...] The points are in [y, x] format normalized to 0-1000.",
            "examples": [
                "Plan a path from the red ball to the blue cup",
                "Create a trajectory to move the pen to the notebook",
                "Plan a collision-free path around obstacles"
            ]
        },
        "segmentation": {
            "name": "图像分割",
            "description": "分割图片中的物体并生成掩码",
            "prompt": "Provide segmentation masks for objects in this image. The answer should follow the JSON format: [{'box_2d': [ymin, xmin, ymax, xmax], 'label': '<label>', 'mask': 'data:image/png;base64,<base64>'}]",
            "examples": [
                "Segment all fruits in the image",
                "Create masks for all people",
                "Segment the robot gripper and objects"
            ]
        },
        "grasp": {
            "name": "抓取规划",
            "description": "规划机器人抓取物体的位置和角度",
            "prompt": "Determine the best grasp points and angles for the objects. Return the answer in the format: [{'box_2d': [], 'label': '<object>'}, {'point': [], 'label': '<grasp_point>'}, {'angle': int, 'label': '<grasp_angle>'}]",
            "examples": [
                "Find the best grasp point for the apple",
                "Determine grasp angle for the bottle",
                "Plan multiple grasp options for the tool"
            ]
        },
        "video_summary": {
            "name": "视频总结",
            "description": "分析视频帧并提供综合的活动和事件总结",
            "prompt": "Analyze this video frame and provide a comprehensive summary of the key activities, objects, and events visible. Focus on robotics-relevant information such as robot movements, object interactions, environmental changes, and task progress. Provide insights that would be useful for understanding the overall video sequence and robotics operations.",
            "examples": [
                "Summarize the robot assembly task progress",
                "Describe the key interactions between robot and objects",
                "Analyze the environmental changes in this video frame",
                "Provide insights about the robotics operation status"
            ]
        }
    }
    
    return jsonify(templates)

if __name__ == '__main__':
    print("🤖 启动 Gemini Robotics ER API 服务器...")
    print(f"📡 默认模型: {AVAILABLE_MODELS[DEFAULT_MODEL]}")
    print(f"📋 可用模型: {', '.join(AVAILABLE_MODELS.keys())}")
    print("🌐 访问地址: http://localhost:5000")
    print("📋 API文档: http://localhost:5000/api/health")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
