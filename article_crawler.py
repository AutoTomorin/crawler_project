import requests
import time
import random
import os
import yaml
from pathlib import Path
from PyQt5.QtCore import QObject, pyqtSignal

class ArticleCrawler(QObject):
    """可控制的多线程爬虫"""
    update_log = pyqtSignal(str)  # 日志信号
    finished = pyqtSignal()       # 完成信号
    
    def __init__(self, max_items=None, log_callback=None):
        super().__init__()
        self.log_callback = log_callback
        self._running = True
        self.max_items = max_items
        
        # 初始化配置
        os.chdir(os.path.dirname(os.path.abspath(__file__)))
        with open("wechat.yaml", "r", encoding='utf-8') as f:
            config = yaml.safe_load(f)
        self.headers = {
            "Cookie": config['cookie'],
            "User-Agent": config['user_agent'] 
        }
        self.params = {
            "action": "list_ex",
            "count": "5",
            "fakeid": config['fakeid'],
            "type": "9",
            "token": config['token'],
            "lang": "zh_CN",
            "f": "json",
            "ajax": "1"
        }
        
    def stop(self):
        """停止爬取"""
        self._running = False
        self.update_log.emit("用户手动停止爬取")
        
    def run(self):
        """执行爬取"""
        try:
            with open("app_msg_list.csv", "w", encoding='utf-8') as f:
                f.write("文章标识符aid,标题title,链接url,时间time\n")
                
            i = 0
            while self._running:
                self.params["begin"] = str(i * 5)
                
                # 随机延迟
                delay = random.randint(1, 10)
                self.update_log.emit(f"等待 {delay} 秒...")
                time.sleep(delay)
                
                # 发送请求
                resp = requests.get(
                    "https://mp.weixin.qq.com/cgi-bin/appmsg",
                    headers=self.headers,
                    params=self.params,
                    verify=False
                )
                
                # 处理响应
                if resp.json()['base_resp']['ret'] == 200013:
                    self.update_log.emit("触发频率限制，暂停1小时")
                    time.sleep(3600)
                    continue
                    
                if not resp.json()['app_msg_list']:
                    self.update_log.emit("所有文章爬取完成！")
                    break
                    
                # 处理数据
                self._process_page(resp.json(), i)
                
                # 检查最大条目限制
                if self.max_items and i * 5 >= self.max_items:
                    self.update_log.emit(f"已达到最大爬取数 {self.max_items}")
                    break
                    
                i += 1
                
        except Exception as e:
            self.update_log.emit(f"错误: {str(e)}")
        finally:
            self.finished.emit()
            
    def _process_page(self, data, page_num):
        """增强版数据处理"""
        csv_path = Path("app_msg_list.csv").absolute()
        
        # 保存数据
        log_lines = []
        with open(csv_path, 'a', encoding='utf-8') as f:
            for item in data["app_msg_list"]:
                line = f'"{item["aid"]}","{item["title"]}","{item["link"]}","{item["create_time"]}"'
                log_line = f'"{item['title']} (ID: {item['aid']})","{item["link"]}"'
                f.write(line + '\n')
                log_lines.append(log_line)
        
        # 生成日志消息
        log_msg = f"""
第{page_num}页爬取成功:
{"\n".join(log_lines)}
第{page_num}页数据已追加到：
{csv_path}
本页包含{len(data["app_msg_list"])}条记录
----------------------------------------"""

        if self.log_callback:
            self.log_callback(log_msg)  # 通过回调传递路径
        else:
            self.update_log.emit(log_msg)