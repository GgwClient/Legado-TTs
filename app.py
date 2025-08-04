# 安装 flask: pip install Flask
from flask import Flask, request, send_file
import time
import os
import uuid

app = Flask(__name__)

TASK_DIR = "tts_tasks"
os.makedirs(TASK_DIR, exist_ok=True)

# 1. Legado调用的接口 - 【注意】修改了这里
@app.route('/tts', methods=['POST']) # URL路径可以自定义，这里改成 /tts
def legado_tts():
    # 从表单数据中获取文本，而不是JSON
    text = request.form.get('text', '') 
    if not text:
        return "Error: No text provided", 400

    task_id = str(uuid.uuid4())
    text_file = os.path.join(TASK_DIR, f"{task_id}.txt")
    audio_file = os.path.join(TASK_DIR, f"{task_id}.mp3") # 假设是mp3格式

    with open(text_file, 'w', encoding='utf-8') as f:
        f.write(text)
        
    print(f"创建任务 {task_id}: {text[:30]}...") # 打印部分文本

    timeout = 30 # 等待30秒超时
    start_time = time.time()
    while not os.path.exists(audio_file):
        if time.time() - start_time > timeout:
            print(f"任务 {task_id} 超时！")
            return "Error: TTS generation timed out", 504
        time.sleep(0.2)
        
    print(f"任务 {task_id} 完成，返回音频。")
    
    response = send_file(audio_file, mimetype='audio/mpeg')
    
    # 清理临时文件，延迟一点删除，确保文件发送完毕
    time.sleep(1) 
    try:
        os.remove(text_file)
        os.remove(audio_file)
    except Exception as e:
        print(f"清理文件失败: {e}")

    return response

# 2. 油猴脚本轮询，看有没有新任务
@app.route('/get-task', methods=['GET'])
def get_task():
    tasks = [f for f in os.listdir(TASK_DIR) if f.endswith('.txt')]
    if tasks:
        task_id = tasks[0].replace('.txt', '')
        text_file = os.path.join(TASK_DIR, tasks[0])
        with open(text_file, 'r', encoding='utf-8') as f:
            text = f.read()
        return {"task_id": task_id, "text": text}
    return {"task_id": None}

# 3. 油猴脚本上传录音文件的接口
@app.route('/upload-audio/<task_id>', methods=['POST'])
def upload_audio(task_id):
    audio_file_path = os.path.join(TASK_DIR, f"{task_id}.mp3")
    with open(audio_file_path, 'wb') as f:
        f.write(request.data)
    print(f"收到任务 {task_id} 的音频。")
    return "OK"

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000)