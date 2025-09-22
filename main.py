import os
import sys
from pathlib import Path
import pandas as pd
from bs4 import BeautifulSoup
import requests
import time
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTabWidget, 
                            QVBoxLayout, QWidget, QPushButton, 
                            QTextEdit, QLabel, QTextBrowser , 
                            QLineEdit, QMessageBox, QHBoxLayout)
from PyQt5.QtCore import QThread

# 将工作目录切换为脚本所在目录
os.chdir(os.path.dirname(os.path.abspath(__file__)))

def get_save_path(filename):
    """获取安全的文件保存路径"""
    base_dir = Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).parent
    target = base_dir / filename
    return target.resolve()

class WeChatCrawlerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("微信公众号爬虫工具")
        self.setGeometry(100, 100, 800, 600)
        
        self.initUI()
        
    def initUI(self):
        # 创建主窗口部件
        self.tabs = QTabWidget()
        
        # 创建三个标签页
        self.tab1 = QWidget()
        self.tab2 = QWidget()
        self.tab3 = QWidget()
        
        # 添加标签页
        self.tabs.addTab(self.tab1, "获取Cookie")
        self.tabs.addTab(self.tab2, "爬取文章列表")
        self.tabs.addTab(self.tab3, "关键词搜索")
        
        # 设置标签页内容
        self.setupTab1()
        self.setupTab2()
        self.setupTab3()
        
        # 设置中心部件
        self.setCentralWidget(self.tabs)
    
    def setupTab1(self):
        layout = QVBoxLayout()
        
        self.label1 = QLabel("获取微信公众号的Cookie和Token")
        self.btn1 = QPushButton("启动Chrome浏览器")
        self.btn4 = QPushButton("点击进行下一步")
        self.text1 = QTextEdit()
        self.text1.setReadOnly(True)
        
        self.btn1.clicked.connect(self.run_get_cookie)
        self.btn4.setEnabled(False)  # 初始禁用
        self.btn4.setStyleSheet("""
            QPushButton:disabled {
                color: gray;
                 background-color: #DDDDDD;
            }
        """)
        self.btn4.clicked.connect(self.run_get_cookie_1)

        layout.addWidget(self.label1)
        layout.addWidget(self.btn1)
        layout.addWidget(self.btn4)
        layout.addWidget(self.text1)
        
        self.tab1.setLayout(layout)
    
    def setupTab2(self):
        layout = QVBoxLayout()
        
        # 添加控制组件
        control_layout = QHBoxLayout()
        self.max_items_input = QLineEdit()
        self.max_items_input.setPlaceholderText("最大爬取条目数（留空为全部）")
        self.start_btn = QPushButton("开始爬取")
        self.stop_btn = QPushButton("停止")
        self.stop_btn.setEnabled(False)
        
        control_layout.addWidget(QLabel("最大爬取数:"))
        control_layout.addWidget(self.max_items_input)
        control_layout.addWidget(self.start_btn)
        control_layout.addWidget(self.stop_btn)
        
        # 日志显示框
        self.crawl_log = QTextBrowser()
        self.crawl_log.setReadOnly(True)
        self.crawl_log.setOpenLinks(False)
        
        layout.addLayout(control_layout)
        layout.addWidget(self.crawl_log)
        self.tab2.setLayout(layout)
        
        # 连接信号
        self.start_btn.clicked.connect(self.start_crawling)
        self.stop_btn.clicked.connect(self.stop_crawling)
    
    def setupTab3(self):
        layout = QVBoxLayout()
        
        self.label3 = QLabel("按关键词筛选已爬取的文章")
        self.keyword_input = QLineEdit()
        self.keyword_input.setPlaceholderText("输入关键词，用逗号分隔")
        self.btn3 = QPushButton("开始搜索")
        self.text3 = QTextBrowser()
        self.text3.setReadOnly(True)
        
        self.btn3.clicked.connect(self.run_keyword_search)
        
        layout.addWidget(self.label3)
        layout.addWidget(self.keyword_input)
        layout.addWidget(self.btn3)
        layout.addWidget(self.text3)

        self.result_stats = QLabel()
        self.result_stats.setStyleSheet("font-weight: bold; color: #2c3e50;")
        layout.insertWidget(3, self.result_stats)

        self.tab3.setLayout(layout)
    
    def run_get_cookie(self):
        try:
            self.text1.append("Chrome浏览器已启动，请登录公众号并找到目标公众号")
            from step1 import start_chrome_with_debugging
            from step1 import WeChatCaptureManager

            debug_port = start_chrome_with_debugging()
            self.WeChatCapture=WeChatCaptureManager(debug_port)
            
            self.WeChatCapture.pre_operation_ready.connect(
                lambda: [
                    self.btn4.setEnabled(True),
                    self.btn4.setStyleSheet("")
                ]
            )
            self.WeChatCapture.start_pre_operation()

        except Exception as e:
            QMessageBox.critical(self, "错误", f"运行出错: {str(e)}")

    def run_get_cookie_1(self):
        try:
            self.WeChatCapture.post_operation_result.connect(lambda msg: self.text1.append(str(msg)))
            self.WeChatCapture.finish_post_operation()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"运行出错: {str(e)}")
          
    def start_crawling(self):
        """启动爬虫线程"""
        from article_crawler import ArticleCrawler
        
        try:
            max_items = int(self.max_items_input.text()) if self.max_items_input.text() else None
            self.crawler = ArticleCrawler(
                max_items=max_items,
                log_callback=lambda msg: self.crawl_log.append(msg)
            )
            self.crawler_thread = QThread()
            
            # 连接信号
            self.crawler.update_log.connect(self.crawl_log.append)
            self.crawler.finished.connect(lambda: [
                self.start_btn.setEnabled(True),
                self.stop_btn.setEnabled(False)
            ])
            
            # 启动线程
            self.crawler.moveToThread(self.crawler_thread)
            self.crawler_thread.started.connect(self.crawler.run)
            self.crawler_thread.start()
            
            # 更新UI状态
            self.start_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)
            self.crawl_log.clear()
        except ValueError:
            QMessageBox.warning(self, "输入错误", "请输入有效的数字")
    
    def stop_crawling(self):
        """停止爬虫"""
        if hasattr(self, 'crawler'):
            self.crawler.stop()
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
    
    def run_keyword_search(self):
        keywords = self.keyword_input.text()
        if not keywords:
            QMessageBox.warning(self, "警告", "请输入关键词")
            return
        
        try:
            # 清空旧结果
            self.text3.clear()
            
            # 执行搜索
            raw_results = self._perform_search(keywords.split(','))
            
            if raw_results:
                # 导出并显示结果
                result_info = self._process_and_export(raw_results)
                self._display_results(result_info)
            else:
                self.text3.append("没有找到包含关键词的文章")
                
        except Exception as e:
            QMessageBox.critical(self, "错误", f"搜索出错: {str(e)}")
            self.text3.append(f"发生错误: {str(e)}")

    def _perform_search(self, keywords):
        """封装搜索功能"""
        
        try:
        # 尝试多种编码读取CSV
            encodings = ['utf-8', 'gbk', 'gb18030', 'big5']
            for enc in encodings:
                try:
                    df = pd.read_csv('app_msg_list.csv', encoding=enc)
                    break
                except UnicodeDecodeError:
                    continue
            else:
                raise Exception("无法确定CSV文件编码，请手动检查")
        
            results = []
            for _, row in df.iterrows():
                try:
                    # 更新进度显示
                    self.text3.append(f"正在处理: {row['标题title']}")
                    QApplication.processEvents()  # 保持UI响应
                    
                    # 发送请求
                    headers = {
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3'
                    }
                    response = requests.get(row['链接url'], headers=headers, timeout=10)
                    response.encoding = 'UTF-8'  # 或自动检测编码
                    
                    # 解析内容
                    soup = BeautifulSoup(response.text, 'html.parser')
                    text = soup.get_text()

                    print("文本预览:", text[:200].replace('\n',' '))
                    
                    # 检查关键词
                    found = [kw for kw in keywords if kw in text]
                    if found:
                        results.append({
                            '标题': row['标题title'],
                            '链接': row['链接url'],
                            '包含的关键词': ', '.join(found)
                        })
                        
                    time.sleep(0.5)  # 防止请求过快
                    
                except Exception as e:
                    self.text3.append(f"处理 {row['标题title']} 时出错: {str(e)}")
                    continue
        except Exception as e:
            raise Exception(f"读取CSV文件失败: {str(e)}")        
        return results

    def _display_results(self, result_info):
        """统一结果显示逻辑"""
        # 显示统计信息
        self.text3.append(f"找到 {result_info['count']} 条匹配结果")
        self.text3.append(f"示例文章：{result_info['first_title']}")
        
        # 添加可点击路径
        dir_path = Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).parent
        self.text3.append(f"结果文件位置:{dir_path}")
    
    def _process_and_export(self, results):
        """处理结果并导出CSV"""
        output_path = self._export_results(results)
        return {
            'path': str(output_path),
            'count': len(results),
            'first_title': results[0]['标题']
        }

    def _export_results(self, results):
        """导出结果到CSV"""
        output_path = get_save_path('search_result.csv')
        
        pd.DataFrame(results).to_csv(
            output_path,
            index=False,
            columns=['标题', '链接'],
            encoding='utf-8-sig'
        )
        
        return output_path.resolve()
    
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = WeChatCrawlerApp()
    window.show()
    sys.exit(app.exec_())