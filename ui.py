import gradio as gr
import os
import json
from datetime import date
from datetime import datetime
import traceback
from typing import Dict, Any

# 从 rag.py 导入所有后端函数
from rag import (
    get_knowledge_bases,
    create_knowledge_base,
    delete_knowledge_base,
    get_kb_files,
    batch_upload_to_kb,
    process_question_with_reasoning,
    build_kg_for_kb_file,
    build_kg_for_entire_kb,
    get_kg_statistics,
    query_with_kg_enhancement,
    KB_BASE_DIR,
    DEFAULT_KB,
    extract_text_from_pdf,  # 添加PDF文本提取函数
    ask_question_parallel,
    # 笔记助手后端API
    load_notes,
    save_note_to_kb,
    delete_note_from_kb,
    get_note_by_id,
    # 错题本后端API
    ocr_images_to_texts,
    analyze_text_wrong_problems,
    save_wrong_problem,
    delete_wrong_problem,
    load_wrong_problems,
    format_wrong_problems_display,
    # 家长视图后端API
    generate_parent_report,
    get_learning_statistics
)

# Gradio 界面 - 修改为支持多知识库
custom_css = """
.web-search-toggle .form { display: flex !important; align-items: center !important; }
.web-search-toggle .form > label { order: 2 !important; margin-left: 10px !important; }
.web-search-toggle .checkbox-wrap { order: 1 !important; background: #d4e4d4 !important; border-radius: 15px !important; padding: 2px !important; width: 50px !important; height: 28px !important; }
.web-search-toggle .checkbox-wrap .checkbox-container { width: 24px !important; height: 24px !important; transition: all 0.3s ease !important; }
.web-search-toggle input:checked + .checkbox-wrap { background: #2196F3 !important; }
.web-search-toggle input:checked + .checkbox-wrap .checkbox-container { transform: translateX(22px) !important; }
#search-results { max-height: 400px; overflow-y: auto; border: 1px solid #2196F3; border-radius: 5px; padding: 10px; background-color: #e7f0f9; }
#question-input { border-color: #2196F3 !important; }
#answer-output { background-color: #f0f7f0; border-color: #2196F3 !important; max-height: 400px; overflow-y: auto; }
.submit-btn { background-color: #2196F3 !important; border: none !important; }
.reasoning-steps { background-color: #f0f7f0; border: 1px dashed #2196F3; padding: 10px; margin-top: 10px; border-radius: 5px; }
.loading-spinner { display: inline-block; width: 20px; height: 20px; border: 3px solid rgba(33, 150, 243, 0.3); border-radius: 50%; border-top-color: #2196F3; animation: spin 1s ease-in-out infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
.stream-update { animation: fade 0.5s ease-in-out; }
@keyframes fade { from { background-color: rgba(33, 150, 243, 0.1); } to { background-color: transparent; } }
.status-box { padding: 10px; border-radius: 5px; margin-bottom: 10px; font-weight: bold; }
.status-processing { background-color: #e3f2fd; color: #1565c0; border-left: 4px solid #2196F3; }
.status-success { background-color: #e8f5e9; color: #2e7d32; border-left: 4px solid #4CAF50; }
.status-error { background-color: #ffebee; color: #c62828; border-left: 4px solid #f44336; }
.multi-hop-toggle .form { display: flex !important; align-items: center !important; }
.multi-hop-toggle .form > label { order: 2 !important; margin-left: 10px !important; }
.multi-hop-toggle .checkbox-wrap { order: 1 !important; background: #d4e4d4 !important; border-radius: 15px !important; padding: 2px !important; width: 50px !important; height: 28px !important; }
.multi-hop-toggle .checkbox-wrap .checkbox-container { width: 24px !important; height: 24px !important; transition: all 0.3s ease !important; }
.multi-hop-toggle input:checked + .checkbox-wrap { background: #4CAF50 !important; }
.multi-hop-toggle input:checked + .checkbox-wrap .checkbox-container { transform: translateX(22px) !important; }
.kb-management { border: 1px solid #2196F3; border-radius: 5px; padding: 15px; margin-bottom: 15px; background-color: #f0f7ff; }
.kb-selector { margin-bottom: 10px; }
/* 缩小文件上传区域高度 */
.compact-upload {
    margin-bottom: 10px;
}

.file-upload.compact {
    padding: 10px;  /* 减小内边距 */
    min-height: 120px; /* 减小最小高度 */
    margin-bottom: 10px;
}

/* 优化知识库内容显示区域 */
.kb-files-list {
    height: 400px;
    overflow-y: auto;
}

/* 确保右侧列有足够空间 */
#kb-files-group {
    height: 100%;
    display: flex;
    flex-direction: column;
}
.kb-files-list { max-height: 250px; overflow-y: auto; border: 1px solid #ccc; border-radius: 5px; padding: 10px; margin-top: 10px; background-color: #f9f9f9; }
#kb-management-container {
    max-width: 800px !important;
    margin: 0 !important; /* 移除自动边距，靠左对齐 */
    margin-left: 20px !important; /* 添加左边距 */
}
.container {
    max-width: 1200px !important;
    margin: 0 auto !important;
}
.file-upload {
    border: 2px dashed #2196F3;
    padding: 15px;
    border-radius: 10px;
    background-color: #f0f7ff;
    margin-bottom: 15px;
}
.tabs.tab-selected {
    background-color: #e3f2fd;
    border-bottom: 3px solid #2196F3;
}
.group {
    border: 1px solid #e0e0e0;
    border-radius: 8px;
    padding: 10px;
    margin-bottom: 15px;
    background-color: #fafafa;
}

/* 添加更多针对知识库管理页面的样式 */
#kb-controls, #kb-file-upload, #kb-files-group {
    width: 100% !important;
    max-width: 800px !important;
    margin-right: auto !important;
}

/* 修改Gradio默认的标签页样式以支持左对齐 */
.tabs > .tab-nav > button {
    flex: 0 1 auto !important; /* 修改为不自动扩展，只占用必要空间 */
}
.tabs > .tabitem {
    padding-left: 0 !important; /* 移除左边距，使内容靠左 */
}
/* 对于首页的顶部标题部分 */
#app-container h1, #app-container h2, #app-container h3, 
#app-container > .prose {
    text-align: left !important;
    padding-left: 20px !important;
}

/* 基础主题优化 */
#app-container {
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
}

/* ========== 知识库管理 - 蓝色科技主题 ========== */
#kb-management-tab {
    --kb-primary: #2196F3;
    --kb-secondary: #64B5F6;
    --kb-bg: #E3F2FD;
    --kb-accent: #1E88E5;
}

#kb-management-tab .gradio-container {
    background: linear-gradient(135deg, rgba(33, 150, 243, 0.05), rgba(100, 181, 246, 0.1)) !important;
}

#kb-management-tab .gr-button-primary {
    background: linear-gradient(135deg, var(--kb-primary), var(--kb-accent)) !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 12px rgba(33, 150, 243, 0.25) !important;
    color: white !important;
}

#kb-management-tab .gr-button-primary:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 16px rgba(33, 150, 243, 0.35) !important;
}

#kb-management-tab .file-upload.compact {
    border: 2px dashed var(--kb-secondary) !important;
    background-color: rgba(100, 181, 246, 0.15) !important;
    transition: all 0.3s ease !important;
}

#kb-management-tab .file-upload.compact:hover {
    border-color: var(--kb-primary) !important;
    background-color: rgba(100, 181, 246, 0.25) !important;
}

#kb-management-tab .kb-management {
    border: 2px solid var(--kb-primary) !important;
    border-radius: 12px !important;
    background: linear-gradient(145deg, var(--kb-bg), #ffffff) !important;
    box-shadow: 0 4px 15px rgba(33, 150, 243, 0.2) !important;
}

#kb-management-tab h1, #kb-management-tab h2, #kb-management-tab h3 {
    color: var(--kb-accent) !important;
    border-left: 4px solid var(--kb-primary) !important;
    padding-left: 10px !important;
}

/* ========== 学习看板 - 绿色生产力主题 ========== */
#learning-board-tab {
    --lb-primary: #4CAF50;
    --lb-secondary: #81C784;
    --lb-bg: #E8F5E9;
    --lb-accent: #388E3C;
}

#learning-board-tab .gradio-container {
    background: linear-gradient(135deg, rgba(76, 175, 80, 0.05), rgba(129, 199, 132, 0.1)) !important;
}

#learning-board-tab .gr-button-primary {
    background: linear-gradient(135deg, var(--lb-primary), var(--lb-accent)) !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 12px rgba(76, 175, 80, 0.25) !important;
    color: white !important;
}

#learning-board-tab .gr-button-primary:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 16px rgba(76, 175, 80, 0.35) !important;
}

#learning-board-tab .timer-display {
    font-family: 'Courier New', monospace !important;
    font-size: 1.8em !important;
    font-weight: bold !important;
    color: var(--lb-accent) !important;
    background: linear-gradient(135deg, rgba(129, 199, 132, 0.2), rgba(76, 175, 80, 0.1)) !important;
    padding: 15px 25px !important;
    border-radius: 10px !important;
    border: 2px solid var(--lb-secondary) !important;
    text-align: center !important;
}

#learning-board-tab .gr-group {
    border: 2px solid var(--lb-primary) !important;
    border-radius: 12px !important;
    background: linear-gradient(145deg, var(--lb-bg), #ffffff) !important;
    box-shadow: 0 4px 15px rgba(76, 175, 80, 0.2) !important;
}

#learning-board-tab h1, #learning-board-tab h2, #learning-board-tab h3 {
    color: var(--lb-accent) !important;
    border-left: 4px solid var(--lb-primary) !important;
    padding-left: 10px !important;
}

/* ========== 笔记助手 - 紫色创意主题 ========== */
#notes-assistant-tab {
    --na-primary: #9C27B0;
    --na-secondary: #BA68C8;
    --na-bg: #F3E5F5;
    --na-accent: #7B1FA2;
}

#notes-assistant-tab .gradio-container {
    background: linear-gradient(135deg, rgba(156, 39, 176, 0.05), rgba(186, 104, 200, 0.1)) !important;
}

#notes-assistant-tab .gr-button-primary {
    background: linear-gradient(135deg, var(--na-primary), var(--na-accent)) !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 12px rgba(156, 39, 176, 0.25) !important;
    color: white !important;
}

#notes-assistant-tab .gr-button-primary:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 16px rgba(156, 39, 176, 0.35) !important;
}

#notes-assistant-tab textarea, #notes-assistant-tab input[type="text"] {
    border: 2px solid var(--na-secondary) !important;
    border-radius: 8px !important;
    background-color: rgba(186, 104, 200, 0.1) !important;
}

#notes-assistant-tab .gr-column {
    border-radius: 12px !important;
    background: linear-gradient(145deg, var(--na-bg), #ffffff) !important;
    box-shadow: 0 4px 15px rgba(156, 39, 176, 0.15) !important;
}

#notes-assistant-tab h1, #notes-assistant-tab h2, #notes-assistant-tab h3 {
    color: var(--na-accent) !important;
    border-left: 4px solid var(--na-primary) !important;
    padding-left: 10px !important;
}

/* ========== 错题本 - 橙色警示主题 ========== */
#wrong-problem-tab {
    --wp-primary: #FF9800;
    --wp-secondary: #FFB74D;
    --wp-bg: #FFF3E0;
    --wp-accent: #F57C00;
}

#wrong-problem-tab .gradio-container {
    background: linear-gradient(135deg, rgba(255, 152, 0, 0.05), rgba(255, 183, 77, 0.1)) !important;
}

#wrong-problem-tab .gr-button-primary {
    background: linear-gradient(135deg, var(--wp-primary), var(--wp-accent)) !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 12px rgba(255, 152, 0, 0.25) !important;
    color: white !important;
}

#wrong-problem-tab .gr-button-primary:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 16px rgba(255, 152, 0, 0.35) !important;
}

#wrong-problem-tab textarea {
    border: 2px solid var(--wp-secondary) !important;
    border-radius: 8px !important;
    background-color: rgba(255, 183, 77, 0.15) !important;
}

#wrong-problem-tab .gr-button-stop {
    background: linear-gradient(135deg, #F44336, #D32F2F) !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 12px rgba(244, 67, 54, 0.25) !important;
    color: white !important;
}

#wrong-problem-tab h1, #wrong-problem-tab h2, #wrong-problem-tab h3 {
    color: var(--wp-accent) !important;
    border-left: 4px solid var(--wp-primary) !important;
    padding-left: 10px !important;
}

/* ========== 智能问答助手 - 深蓝专业主题 ========== */
#qa-assistant-tab {
    --qa-primary: #1976D2;
    --qa-secondary: #42A5F5;
    --qa-bg: #E3F2FD;
    --qa-accent: #0D47A1;
}

#qa-assistant-tab .gradio-container {
    background: linear-gradient(135deg, rgba(25, 118, 210, 0.05), rgba(66, 165, 245, 0.1)) !important;
}

#qa-assistant-tab .gr-button-primary {
    background: linear-gradient(135deg, var(--qa-primary), var(--qa-accent)) !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 12px rgba(25, 118, 210, 0.25) !important;
    color: white !important;
}

#qa-assistant-tab .gr-button-primary:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 16px rgba(25, 118, 210, 0.35) !important;
}

#qa-assistant-tab .chatbot {
    border: 2px solid var(--qa-primary) !important;
    border-radius: 12px !important;
    background-color: white !important;
    box-shadow: 0 4px 20px rgba(25, 118, 210, 0.15) !important;
}

#qa-assistant-tab #question-input {
    border: 2px solid var(--qa-secondary) !important;
    border-radius: 10px !important;
    padding: 15px !important;
    font-size: 1.1em !important;
    background-color: rgba(66, 165, 245, 0.1) !important;
}

#qa-assistant-tab h1, #qa-assistant-tab h2, #qa-assistant-tab h3 {
    color: var(--qa-accent) !important;
    border-left: 4px solid var(--qa-primary) !important;
    padding-left: 10px !important;
}

/* ========== 家长视图 - 青色专业主题 ========== */
#parent-view-tab {
    --pv-primary: #0097A7;
    --pv-secondary: #4DD0E1;
    --pv-bg: #E0F7FA;
    --pv-accent: #006064;
}

#parent-view-tab .gradio-container {
    background: linear-gradient(135deg, rgba(0, 151, 167, 0.05), rgba(77, 208, 225, 0.1)) !important;
}

#parent-view-tab .gr-button-primary {
    background: linear-gradient(135deg, var(--pv-primary), var(--pv-accent)) !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 12px rgba(0, 151, 167, 0.25) !important;
    color: white !important;
    padding: 15px 30px !important;
    font-size: 1.1em !important;
}

#parent-view-tab .gr-button-primary:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 16px rgba(0, 151, 167, 0.35) !important;
}

#parent-view-tab .report-display {
    border: 2px solid var(--pv-primary) !important;
    border-radius: 12px !important;
    background: linear-gradient(145deg, var(--pv-bg), #ffffff) !important;
    box-shadow: 0 4px 20px rgba(0, 151, 167, 0.2) !important;
}

#parent-view-tab h1, #parent-view-tab h2, #parent-view-tab h3 {
    color: var(--pv-accent) !important;
    border-left: 4px solid var(--pv-primary) !important;
    padding-left: 10px !important;
}

/* ========== 通用优化 ========== */

/* 卡片式设计 */
.gr-group, .gr-column {
    border-radius: 12px !important;
    padding: 20px !important;
    margin-bottom: 20px !important;
    background-color: white !important;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1) !important;
    transition: all 0.3s ease !important;
    border: 1px solid #e0e0e0 !important;
}

.gr-group:hover, .gr-column:hover {
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15) !important;
    transform: translateY(-3px) !important;
}

/* 标签页样式优化 */
.tabs .tab-nav {
    background-color: #f8f9fa !important;
    border-radius: 10px 10px 0 0 !important;
    padding: 10px 10px 0 10px !important;
    margin-bottom: 20px !important;
}

.tabs .tab-nav button {
    border-radius: 8px 8px 0 0 !important;
    margin-right: 5px !important;
    padding: 12px 24px !important;
    font-weight: 600 !important;
    border: 2px solid transparent !important;
    transition: all 0.3s ease !important;
    background-color: #e9ecef !important;
}

.tabs .tab-nav button:hover {
    background-color: #dee2e6 !important;
}

.tabs .tab-nav button.selected {
    background-color: white !important;
    border-color: #3498db !important;
    border-bottom-color: white !important;
    position: relative !important;
    z-index: 1 !important;
    color: #3498db !important;
}

/* 按钮样式统一 */
.gr-button {
    border-radius: 8px !important;
    padding: 10px 20px !important;
    font-weight: 500 !important;
    transition: all 0.3s ease !important;
    border: 2px solid transparent !important;
    cursor: pointer !important;
}

.gr-button:hover:not(:disabled) {
    transform: translateY(-2px) !important;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2) !important;
}

.gr-button-secondary {
    background-color: #f8f9fa !important;
    border-color: #dee2e6 !important;
    color: #495057 !important;
}

/* 输入框和下拉框样式优化 */
input, textarea, select, .gr-dropdown {
    border-radius: 8px !important;
    border: 2px solid #dee2e6 !important;
    padding: 12px 15px !important;
    transition: all 0.3s ease !important;
    font-size: 1em !important;
}

input:focus, textarea:focus, select:focus, .gr-dropdown:focus-within {
    border-color: #3498db !important;
    box-shadow: 0 0 0 3px rgba(52, 152, 219, 0.1) !important;
    outline: none !important;
}

/* 状态提示样式 */
.status-success {
    background: linear-gradient(135deg, #E8F5E9, #C8E6C9) !important;
    color: #2E7D32 !important;
    border-left: 4px solid #4CAF50 !important;
}

.status-error {
    background: linear-gradient(135deg, #FFEBEE, #FFCDD2) !important;
    color: #C62828 !important;
    border-left: 4px solid #F44336 !important;
}

.status-processing {
    background: linear-gradient(135deg, #E3F2FD, #BBDEFB) !important;
    color: #1565C0 !important;
    border-left: 4px solid #2196F3 !important;
}

/* 标题样式优化 */
h1, h2, h3, h4 {
    color: #2C3E50 !important;
    font-weight: 700 !important;
    margin-bottom: 1.5rem !important;
}

h1 {
    background: linear-gradient(135deg, #3498db, #2c3e50) !important;
    -webkit-background-clip: text !important;
    -webkit-text-fill-color: transparent !important;
    padding-bottom: 15px !important;
    border-bottom: 3px solid #3498db !important;
    font-size: 2.5em !important;
}

h2 {
    color: #3498db !important;
    padding-left: 15px !important;
    border-left: 4px solid #3498db !important;
    font-size: 1.8em !important;
}

h3 {
    color: #2C3E50 !important;
    font-size: 1.4em !important;
    margin-top: 1.5rem !important;
}

/* 滚动条美化 */
::-webkit-scrollbar {
    width: 10px !important;
    height: 10px !important;
}

::-webkit-scrollbar-track {
    background: #f1f1f1 !important;
    border-radius: 5px !important;
}

::-webkit-scrollbar-thumb {
    background: #3498db !important;
    border-radius: 5px !important;
}

::-webkit-scrollbar-thumb:hover {
    background: #2980b9 !important;
}

/* 图标美化 */
.gr-button-primary::before {
    content: "✨ " !important;
}

.gr-button-stop::before {
    content: "⚠️ " !important;
}

/* 加载动画优化 */
.loading-spinner {
    border: 3px solid rgba(52, 152, 219, 0.1) !important;
    border-radius: 50% !important;
    border-top: 3px solid #3498db !important;
    animation: spin 1s linear infinite !important;
    width: 30px !important;
    height: 30px !important;
}

@keyframes spin {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
}

/* 响应式优化 */
@media (max-width: 768px) {
    .gr-row {
        flex-direction: column !important;
    }
    
    .gr-column {
        width: 100% !important;
        min-width: 100% !important;
        margin-bottom: 15px !important;
    }
    
    .tabs .tab-nav {
        flex-wrap: wrap !important;
    }
    
    .tabs .tab-nav button {
        flex: 1 1 auto !important;
        margin-bottom: 5px !important;
        padding: 10px 15px !important;
        font-size: 0.9em !important;
    }
    
    h1 {
        font-size: 2em !important;
    }
    
    h2 {
        font-size: 1.5em !important;
    }
    
    h3 {
        font-size: 1.2em !important;
    }
}
"""

# 自定义主题
custom_theme = gr.themes.Soft(
    primary_hue="blue",
    secondary_hue="blue",
    neutral_hue="gray",
    text_size="lg",
    spacing_size="md",
    radius_size="md"
)

# 添加简单的JavaScript，通过html组件实现
js_code = """
<script>
// Load MathJax for LaTeX rendering in Markdown previews
window.MathJax = {
  tex: { inlineMath: [['$', '$'], ['\\(', '\\)']], displayMath: [['$$','$$']] },
  svg: { fontCache: 'global' }
};
(function() {
  var mj = document.createElement('script');
  mj.src = 'https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-chtml.js';
  mj.async = true;
  document.head.appendChild(mj);
})();

document.addEventListener('DOMContentLoaded', function() {
    // 当页面加载完毕后，找到提交按钮，并为其添加点击事件
    const observer = new MutationObserver(function(mutations) {
        // 找到提交按钮
        const submitButton = document.querySelector('button[data-testid="submit"]');
        if (submitButton) {
            submitButton.addEventListener('click', function() {
                // 找到检索标签页按钮并点击它
                setTimeout(function() {
                    const retrievalTab = document.querySelector('[data-testid="tab-button-retrieval-tab"]');
                    if (retrievalTab) retrievalTab.click();
                }, 100);
            });
            observer.disconnect(); // 一旦找到并设置事件，停止观察
        }
    });
    
    // 开始观察文档变化
    observer.observe(document.body, { childList: true, subtree: true });

    // 监听DOM变化，触发MathJax重新排版，使$...$与$$...$$公式正确渲染
    const mjObserver = new MutationObserver(function(mutations) {
        if (window.MathJax && window.MathJax.typesetPromise) {
            window.MathJax.typesetPromise();
        }
    });
    mjObserver.observe(document.body, { childList: true, subtree: true, characterData: true });
});
</script>
"""

# 用于存储当前活跃的计时会话（内存中）
_active_timer_session = {'start_time': None, 'elapsed_seconds': 0, 'is_running': False}

# 获取学习看板文件路径
def get_learning_board_path():
    return os.path.join(KB_BASE_DIR, "learning_board.json")

# 加载学习看板数据
def load_learning_board():
    path = get_learning_board_path()
    if os.path.exists(path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {"tasks": [], "study_records": []}
    else:
        return {"tasks": [], "study_records": []}

# 保存学习看板数据
def save_learning_board(board: Dict[str, Any]):
    path = get_learning_board_path()
    try:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(board, f, ensure_ascii=False, indent=4)
        return True
    except Exception as e:
        print(f"保存学习看板失败: {e}")
        traceback.print_exc()
        return False

# 构建学习看板 UI 状态
def _build_board_ui_state():
    board = load_learning_board()
    tasks = board.get('tasks', [])
    # 生成任务列表Markdown
    if not tasks:
        tasks_md = "### 待办任务\n\n暂无任务"
        choices = []
    else:
        lines = ["### 待办任务\n"]
        for i, t in enumerate(tasks):
            status = "✅ 已完成" if t.get('completed') else "🔲 未完成"
            lines.append(f"{i+1}. {t.get('title')} — {t.get('est_minutes', 0)} 分钟 — {status}")
        tasks_md = "\n".join(lines)
        choices = [f"{t.get('id')}|{t.get('title')}" for t in tasks]

    # 今日学习时长
    today_str = date.today().isoformat()
    total_today = sum([r.get('minutes', 0) for r in board.get('study_records', []) if r.get('date') == today_str])
    today_md = f"**今日学习时长:** {total_today} 分钟"

    # 完成度
    total = len(tasks)
    completed = sum(1 for t in tasks if t.get('completed'))
    percent = int((completed / total) * 100) if total > 0 else 0
    progress_html_str = f"<div style='font-weight:bold'>完成度: {percent}% ({completed}/{total})</div>"

    dropdown_update = gr.update(choices=choices, value=choices[0] if choices else None)
    return tasks_md, dropdown_update, today_md, progress_html_str

# 添加学习任务
def add_task_action(title, est_minutes):
    if not title or not str(title).strip():
        return _build_board_ui_state()
    board = load_learning_board()
    tasks = board.get('tasks', [])
    # 生成唯一id
    existing_ids = [int(t['id'][4:]) for t in tasks if isinstance(t.get('id'), str) and t.get('id').startswith('task') and t.get('id')[4:].isdigit()]
    next_id = max(existing_ids) + 1 if existing_ids else 0
    new_task = {
        'id': f'task{next_id}',
        'title': str(title).strip(),
        'est_minutes': int(est_minutes) if est_minutes else 0,
        'completed': False,
        'created': date.today().isoformat()
    }
    tasks.append(new_task)
    board['tasks'] = tasks
    save_learning_board(board)
    return _build_board_ui_state()

# 解析下拉菜单选项值
def _parse_dropdown_value(val):
    if not val:
        return None
    # format is 'taskX|title'
    if '|' in val:
        return val.split('|', 1)[0]
    return val

# 切换任务完成状态
def toggle_task_action(selection):
    tid = _parse_dropdown_value(selection)
    if not tid:
        return _build_board_ui_state()
    board = load_learning_board()
    tasks = board.get('tasks', [])
    for t in tasks:
        if t.get('id') == tid:
            t['completed'] = not bool(t.get('completed'))
            break
    board['tasks'] = tasks
    save_learning_board(board)
    return _build_board_ui_state()

# 删除学习任务
def delete_task_action(selection):
    tid = _parse_dropdown_value(selection)
    if not tid:
        return _build_board_ui_state()
    board = load_learning_board()
    tasks = board.get('tasks', [])
    tasks = [t for t in tasks if t.get('id') != tid]
    board['tasks'] = tasks
    save_learning_board(board)
    return _build_board_ui_state()

# 格式化时间显示
def _format_time(seconds):
    """格式化秒数为 HH:MM:SS"""
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    return f"{h:02d}:{m:02d}:{s:02d}"

# 计算当前会话已消耗秒数
def _get_current_session_elapsed():
    """获取当前会话已消耗秒数"""
    if _active_timer_session['is_running'] and _active_timer_session['start_time']:
        elapsed = (datetime.now() - _active_timer_session['start_time']).total_seconds()
        return _active_timer_session['elapsed_seconds'] + int(elapsed)
    return _active_timer_session['elapsed_seconds']

# 开始计时
def start_timer_action():
    """开始计时"""
    if not _active_timer_session['is_running']:
        _active_timer_session['is_running'] = True
        _active_timer_session['start_time'] = datetime.now()
    # 返回当前计时显示、开始/暂停按钮状态
    current_elapsed = _get_current_session_elapsed()
    time_str = _format_time(current_elapsed)
    return time_str, gr.update(interactive=False), gr.update(interactive=True)

# 暂停计时
def pause_timer_action():
    """暂停计时"""
    if _active_timer_session['is_running'] and _active_timer_session['start_time']:
        elapsed = (datetime.now() - _active_timer_session['start_time']).total_seconds()
        _active_timer_session['elapsed_seconds'] += int(elapsed)
        _active_timer_session['is_running'] = False
        _active_timer_session['start_time'] = None
    current_elapsed = _get_current_session_elapsed()
    time_str = _format_time(current_elapsed)
    return time_str, gr.update(interactive=True), gr.update(interactive=False)

# 保存本次学习对话
def save_session_action():
    """保存本次学习会话"""
    current_elapsed = _get_current_session_elapsed()
    minutes = int(current_elapsed / 60) if current_elapsed > 0 else 0
    if minutes <= 0:
        return _build_board_ui_state()
    
    board = load_learning_board()
    recs = board.get('study_records', [])
    today_str = date.today().isoformat()
    recs.append({'date': today_str, 'minutes': minutes})
    board['study_records'] = recs
    save_learning_board(board)
    
    # 重置计时器
    _active_timer_session['is_running'] = False
    _active_timer_session['start_time'] = None
    _active_timer_session['elapsed_seconds'] = 0
    
    return _build_board_ui_state()

# 清空今日学习记录
def clear_today_action():
    board = load_learning_board()
    today = date.today().isoformat()
    recs = [r for r in board.get('study_records', []) if r.get('date') != today]
    board['study_records'] = recs
    save_learning_board(board)
    return _build_board_ui_state()

# 创建知识库函数
def create_kb_and_refresh(kb_name):
    result = create_knowledge_base(kb_name)
    kbs = get_knowledge_bases()
    # 更新两个下拉菜单
    return result, gr.update(choices=kbs, value=kb_name if "创建成功" in result else None), gr.update(choices=kbs, value=kb_name if "创建成功" in result else None)

# 刷新知识库列表
def refresh_kb_list():
    kbs = get_knowledge_bases()
    # 更新两个下拉菜单
    return gr.update(choices=kbs, value=kbs[0] if kbs else None), gr.update(choices=kbs, value=kbs[0] if kbs else None)

# 删除知识库
def delete_kb_and_refresh(kb_name):
    result = delete_knowledge_base(kb_name)
    kbs = get_knowledge_bases()
    # 更新两个下拉菜单
    return result, gr.update(choices=kbs, value=kbs[0] if kbs else None), gr.update(choices=kbs, value=kbs[0] if kbs else None)

# 更新知识库文件列表
def update_kb_files_list(kb_name):
    if not kb_name:
        return "未选择知识库"
    
    files = get_kb_files(kb_name)
    kb_dir = os.path.join(KB_BASE_DIR, kb_name)
    has_index = os.path.exists(os.path.join(kb_dir, "semantic_chunk.index"))
    
    if not files:
        files_str = "知识库中暂无文件"
    else:
        files_str = "**文件列表:**\n\n" + "\n".join([f"- {file}" for file in files])
    
    index_status = "\n\n**索引状态:** " + ("✅ 已建立索引" if has_index else "❌ 未建立索引")
    
    return f"### 知识库: {kb_name}\n\n{files_str}{index_status}"

# 同步知识库选择 - 管理界面到对话界面
def sync_kb_to_chat(kb_name):
    return gr.update(value=kb_name)

# 同步知识库选择 - 对话界面到管理界面
def sync_chat_to_kb(kb_name):
    return gr.update(value=kb_name), update_kb_files_list(kb_name)

# 处理文件上传到指定知识库
def process_upload_to_kb(files, kb_name):
    if not kb_name:
        return "错误：未选择知识库"
    
    result = batch_upload_to_kb(files, kb_name)
    # 更新知识库文件列表
    files_list = update_kb_files_list(kb_name)
    return result, files_list

# 知识库选择变化时
def on_kb_change(kb_name):
    if not kb_name:
        return "未选择知识库", "选择知识库查看文件..."
    
    kb_dir = os.path.join(KB_BASE_DIR, kb_name)
    has_index = os.path.exists(os.path.join(kb_dir, "semantic_chunk.index"))
    status = f"已选择知识库: {kb_name}" + (" (已建立索引)" if has_index else " (未建立索引)")
    
    # 更新文件列表
    files_list = update_kb_files_list(kb_name)
    
    return status, files_list

# 构建 Gradio UI
def build_ui():
    """构建并返回Gradio UI"""
    with gr.Blocks(title="学术知识问答系统", theme=custom_theme, css=custom_css, elem_id="app-container") as demo:
        with gr.Column(elem_id="header-container"):
            gr.Markdown("""
            # 📖 AI智能学习助手
            **智能学术学习助手，支持多知识库管理、多轮对话、普通语义检索和高级多跳推理**  
            本系统支持创建多个知识库，上传TXT/PDF/MD等常见文本文件，通过语义向量检索或创新的多跳推理机制提供学术信息问答服务。
            """)
        
        # 添加JavaScript脚本
        gr.HTML(js_code, visible=False)
        
        # 使用State来存储对话历史
        chat_history_state = gr.State([])
        
        # 创建标签页
        with gr.Tabs() as tabs:
            # 知识库管理标签页
            with gr.TabItem("知识库管理"):
                with gr.Row(elem_id="kb-management-tab", elem_classes="theme-kb"):
                    # 左侧列：控制区conda 
                    with gr.Column(scale=1, min_width=400):
                        gr.Markdown("### 📚 知识库管理与构建")
                        
                        with gr.Row(elem_id="kb-controls"):
                            with gr.Column(scale=1):
                                new_kb_name = gr.Textbox(
                                    label="新知识库名称",
                                    placeholder="输入新知识库名称",
                                    lines=1
                                )
                                create_kb_btn = gr.Button("创建知识库", variant="primary", scale=1)
                        
                            with gr.Column(scale=1):
                                current_kbs = get_knowledge_bases()
                                kb_dropdown = gr.Dropdown(
                                    label="选择知识库",
                                    choices=current_kbs,
                                    value=DEFAULT_KB if DEFAULT_KB in current_kbs else (current_kbs[0] if current_kbs else None),
                                    elem_classes="kb-selector"
                                )
                                
                                with gr.Row():
                                    refresh_kb_btn = gr.Button("刷新列表", size="sm", scale=1)
                                    delete_kb_btn = gr.Button("删除知识库", size="sm", variant="stop", scale=1)
                        
                        kb_status = gr.Textbox(label="知识库状态", interactive=False, placeholder="选择或创建知识库")
                        
                        with gr.Group(elem_id="kb-file-upload", elem_classes="compact-upload"):
                            gr.Markdown("### 📄 上传文件到知识库")
                            file_upload = gr.File(
                                label="选择文件（支持多选：.txt, .md, .json, .csv, .py, .html, .pdf 等文本文件）",
                                type="filepath",
                                file_types=[".txt", ".md", ".markdown", ".json", ".csv", ".py", ".html", ".pdf"],
                                file_count="multiple",
                                elem_classes="file-upload compact"
                            )
                            upload_status = gr.Textbox(label="上传状态", interactive=False, placeholder="上传后显示状态")
                        
                        kb_select_for_chat = gr.Dropdown(
                            label="为对话选择知识库",
                            choices=current_kbs,
                            value=DEFAULT_KB if DEFAULT_KB in current_kbs else (current_kbs[0] if current_kbs else None),
                            visible=False  # 隐藏，仅用于同步
                        )
                            
                    with gr.Column(scale=1, min_width=400):
                        with gr.Group(elem_id="kb-files-group"):
                            gr.Markdown("### 📋 知识库内容")
                            
                            # 知识图谱批量构建按钮
                            with gr.Row():
                                build_kg_all_btn = gr.Button(
                                    "🧠 为当前知识库构建知识图谱", 
                                    variant="primary",
                                    scale=2
                                )
                            kg_build_all_status = gr.Textbox(
                                label="知识图谱构建状态",
                                interactive=False,
                                lines=8,
                                placeholder="点击按钮开始为整个知识库构建知识图谱..."
                            )
                            
                            # 初始化时显示默认知识库的文件列表
                            initial_kb = DEFAULT_KB if DEFAULT_KB in current_kbs else (current_kbs[0] if current_kbs else None)
                            initial_files = update_kb_files_list(initial_kb) if initial_kb else "选择知识库查看文件..."
                            kb_files_list = gr.Markdown(
                                value=initial_files,
                                elem_classes="kb-files-list"
                            )
                    
                    # 用于对话界面的知识库选择器
                    kb_select_for_chat = gr.Dropdown(
                        label="为对话选择知识库",
                        choices=current_kbs,
                        value=DEFAULT_KB if DEFAULT_KB in current_kbs else (current_kbs[0] if current_kbs else None),
                        visible=False  # 隐藏，仅用于同步
                    )
            
            # 学习看板标签页
            with gr.TabItem("学习看板"):
                with gr.Row(elem_id="learning-board-tab"):
                    with gr.Column(scale=1, min_width=300):
                        gr.Markdown("### 📝 学习看板")
                        task_title_input = gr.Textbox(label="任务标题", placeholder="例如：复习线性代数", lines=1)
                        task_est_input = gr.Number(label="预计分钟", value=30)
                        with gr.Row():
                            add_task_btn = gr.Button("添加任务", variant="primary")
                            refresh_board_btn = gr.Button("🔄 刷新数据", variant="secondary", size="sm")
                        with gr.Row():
                            task_select_dropdown = gr.Dropdown(label="选择任务（用于操作）", choices=[], value=None)
                            toggle_task_btn = gr.Button("切换完成状态", size="sm")
                            delete_task_btn = gr.Button("删除任务", size="sm", variant="stop")
                        with gr.Row():
                            timer_display = gr.Textbox(label="⏱️ 本次学习时长", value="00:00:00", interactive=False, elem_classes="timer-display")
                            timer_state = gr.State(0)  # 保存计时器秒数
                            session_start_time = gr.State(None)  # 保存会话开始时间
                        with gr.Row():
                            start_timer_btn = gr.Button("▶️ 开始计时", size="sm", variant="primary")
                            pause_timer_btn = gr.Button("⏸️ 暂停计时", size="sm")
                            save_session_btn = gr.Button("💾 保存此次学习", size="sm", variant="primary")
                        clear_today_btn = gr.Button("清空今日记录", size="sm", variant="stop")
                    with gr.Column(scale=2):
                        # 初始化学习看板数据
                        initial_board_state = _build_board_ui_state()
                        tasks_markdown = gr.Markdown(initial_board_state[0])
                        progress_html = gr.HTML(initial_board_state[3])
                        today_time_display = gr.Markdown(initial_board_state[2])

            # 笔记助手标签页
            with gr.TabItem("笔记助手"):
                with gr.Row(elem_id="notes-assistant-tab"):
                    # 左侧：笔记管理
                    with gr.Column(scale=1, min_width=280):
                        gr.Markdown("### 📝 笔记管理")
                        
                        # 知识库选择器（笔记与知识库关联）
                        kb_dropdown_notes = gr.Dropdown(
                            label="选择知识库",
                            choices=current_kbs,
                            value=DEFAULT_KB if DEFAULT_KB in current_kbs else (current_kbs[0] if current_kbs else None),
                        )
                        
                        # 笔记列表（下拉框）
                        notes_dropdown = gr.Dropdown(
                            label="选择笔记",
                            choices=[],
                            value=None,
                            interactive=True
                        )
                        
                        with gr.Row():
                            new_note_btn = gr.Button("📄 新建笔记", size="sm", variant="primary")
                            refresh_notes_btn = gr.Button("🔄 刷新列表", size="sm")
                            delete_note_btn = gr.Button("🗑️ 删除笔记", size="sm", variant="stop")
                        
                        notes_status = gr.Textbox(label="状态", interactive=False, placeholder="选择或创建笔记")
                    
                    # 中间：笔记编辑器
                    with gr.Column(scale=2):
                        gr.Markdown("### ✍️ 笔记编辑器")
                        
                        note_title_input = gr.Textbox(
                            label="笔记标题",
                            placeholder="输入笔记标题...",
                            lines=1
                        )
                        
                        note_content_input = gr.Textbox(
                            label="笔记内容（支持 Markdown 与 LaTeX）",
                            placeholder="在此输入或粘贴 Markdown 内容，例如：\n# 标题\n段落内容，支持行内公式 $a_1$ 和块级公式 $$E=mc^2$$\n\n提示：未来版本将支持语音转文本功能！",
                            lines=15,
                            elem_classes="note-textarea"
                        )
                        
                        note_tags_input = gr.Textbox(
                            label="标签（用逗号分隔）",
                            placeholder="例如：算法,数据结构,重点",
                            lines=1
                        )
                        
                        with gr.Row():
                            save_note_btn = gr.Button("💾 保存笔记", variant="primary")
                            clear_note_btn = gr.Button("🔄 清空编辑器", variant="secondary")
                            preview_md_btn = gr.Button("🔎 预览 Markdown", size="sm")
                            live_preview_checkbox = gr.Checkbox(label="实时预览", value=False)
                        
                        # Markdown 渲染预览区域
                        note_preview_md = gr.Markdown(value="", label="预览 (Markdown)")
                        
                        # 隐藏的state用于存储当前笔记ID
                        current_note_id = gr.State(None)
                    
                    # 右侧：知识库文件预览
                    with gr.Column(scale=1, min_width=300):
                        gr.Markdown("### 📂 知识库文件预览")
                        
                        kb_files_dropdown = gr.Dropdown(
                            label="选择文件",
                            choices=[],
                            value=None,
                            interactive=True
                        )
                        
                        with gr.Row():
                            refresh_files_btn = gr.Button("🔄 刷新文件", size="sm")
                            open_file_btn = gr.Button("📂 打开文件", size="sm", variant="primary")
                            build_kg_btn = gr.Button("🧠 为文件构建知识图谱", size="sm", variant="primary")
                        
                        file_preview_text = gr.Textbox(
                            label="文件内容预览",
                            placeholder="选择文件查看内容（支持 .txt, .md, .py, .json 等文本文件）",
                            lines=20,
                            interactive=False,
                            max_lines=20
                        )
                        
                        file_info_text = gr.Textbox(
                            label="文件信息",
                            interactive=False,
                            placeholder="文件大小、修改时间等信息"
                        )
                        kg_build_status = gr.Textbox(label="知识图谱构建状态", interactive=False, placeholder="点击上方按钮开始构建...")

            # 错题本标签页（与其它四个页面并列）
            with gr.TabItem("错题本"):
                with gr.Row(elem_id="wrong-problem-tab"):
                    with gr.Column(scale=1, min_width=320):
                        gr.Markdown("### 🧩 错题本：上传图片→OCR→编辑→生成\n支持拍照或图片文件（jpg/png）")
                        wrong_images = gr.File(
                            label="上传错题图片（单张或多张）",
                            type="filepath",
                            file_count="multiple",
                            file_types=[".png", ".jpg", ".jpeg", ".bmp"]
                        )
                        ocr_btn = gr.Button("识别并填充到编辑框", variant="primary")
                        level_dropdown = gr.Dropdown(
                            label="难度水平",
                            choices=["auto", "easy", "medium", "hard"],
                            value="auto"
                        )
                        count_input = gr.Number(label="生成题目数量", value=5, minimum=1, maximum=20)
                        tags_input = gr.Textbox(label="标签（逗号分隔）", placeholder="例如：数学,代数,难题")
                        with gr.Row():
                            gen_wrong_btn = gr.Button("使用编辑内容生成结果", variant="primary")
                            save_wrong_btn = gr.Button("💾 加入错题本", variant="secondary")
                        view_records_btn = gr.Button("📖 查看错题记录", variant="secondary")
                        wrong_problem_selector = gr.Dropdown(
                            label="选择错题（用于删除）",
                            choices=[],
                            value=None
                        )
                        delete_wrong_btn = gr.Button("🗑️ 删除选中错题", variant="stop", size="sm")
                        save_status = gr.Textbox(label="操作状态", interactive=False, placeholder="等待操作...")
                    with gr.Column(scale=2):
                        wrong_editor = gr.Textbox(label="识别与编辑内容（Markdown）", lines=12, elem_classes="wrong-textarea")
                        with gr.Row():
                            wrong_preview_btn = gr.Button("🔎 预览编辑内容", size="sm")
                            wrong_live_preview_checkbox = gr.Checkbox(label="实时预览", value=False)
                        wrong_editor_preview = gr.Markdown(label="编辑内容预览 (Markdown)", value="")
                        wrong_result_md = gr.Markdown(label="结果与建议 (Markdown)", value="等待编辑后生成...")
                        wrong_json = gr.JSON(label="结构化结果", value={})
                        wrong_records_display = gr.Markdown(label="错题记录", value="点击'查看错题记录'按钮查看历史")

                def run_ocr_to_editor(images):
                    files = []
                    if images:
                        files = list(images) if isinstance(images, (list, tuple)) else [images]
                    items = ocr_images_to_texts(files)
                    combined = "\n\n".join([it.get("text", "") for it in items if it.get("text")])
                    return combined or "(OCR未识别到文本，请手动输入或检查图片清晰度)"

                def run_generate_from_editor(text_content, level, count):
                    display, data = analyze_text_wrong_problems(text_content or "", level=str(level), count=int(count or 5))
                    return display, data

                # 编辑框 Markdown 渲染与实时预览
                def render_wrong_markdown(content):
                    if not content:
                        return ""
                    return content

                def live_wrong_preview(content, enabled):
                    if enabled:
                        return content or ""
                    return ""

                def run_save_wrong_problem(content, level, tags):
                    if not content or not content.strip():
                        return "❌ 错题内容不能为空", gr.update()
                    result = save_wrong_problem(content, level=str(level), tags=str(tags or ""))
                    # 刷新错题选择器
                    problems = load_wrong_problems()
                    choices = [(f"{p.get('created', 'Unknown')[:10]} - {p.get('content', '')[:30]}...", p.get('id')) for p in problems]
                    return result, gr.update(choices=choices)

                def run_view_records():
                    # 同时刷新下拉选择器
                    problems = load_wrong_problems()
                    choices = [(f"{p.get('created', 'Unknown')[:10]} - {p.get('content', '')[:30]}...", p.get('id')) for p in problems]
                    return format_wrong_problems_display(), gr.update(choices=choices)

                def run_delete_wrong_problem(problem_id):
                    if not problem_id:
                        return "❌ 请先选择要删除的错题", gr.update(), format_wrong_problems_display()
                    result = delete_wrong_problem(problem_id)
                    # 刷新列表和选择器
                    problems = load_wrong_problems()
                    choices = [(f"{p.get('created', 'Unknown')[:10]} - {p.get('content', '')[:30]}...", p.get('id')) for p in problems]
                    display = format_wrong_problems_display()
                    return result, gr.update(choices=choices, value=None), display

                ocr_btn.click(
                    fn=run_ocr_to_editor,
                    inputs=[wrong_images],
                    outputs=[wrong_editor]
                )
                gen_wrong_btn.click(
                    fn=run_generate_from_editor,
                    inputs=[wrong_editor, level_dropdown, count_input],
                    outputs=[wrong_result_md, wrong_json]
                )
                wrong_preview_btn.click(
                    fn=render_wrong_markdown,
                    inputs=[wrong_editor],
                    outputs=[wrong_editor_preview]
                )
                wrong_editor.change(
                    fn=live_wrong_preview,
                    inputs=[wrong_editor, wrong_live_preview_checkbox],
                    outputs=[wrong_editor_preview]
                )
                save_wrong_btn.click(
                    fn=run_save_wrong_problem,
                    inputs=[wrong_editor, level_dropdown, tags_input],
                    outputs=[save_status, wrong_problem_selector]
                )
                view_records_btn.click(
                    fn=run_view_records,
                    inputs=[],
                    outputs=[wrong_records_display, wrong_problem_selector]
                )
                delete_wrong_btn.click(
                    fn=run_delete_wrong_problem,
                    inputs=[wrong_problem_selector],
                    outputs=[save_status, wrong_problem_selector, wrong_records_display]
                )

            # 智能问答助手标签页
            with gr.TabItem("智能问答助手"):
                with gr.Row(elem_id="qa-assistant-tab"):
                    with gr.Column(scale=1):
                        gr.Markdown("### ⚙️ 对话设置")
                        
                        kb_dropdown_chat = gr.Dropdown(
                            label="选择知识库进行对话",
                            choices=current_kbs,
                            value=DEFAULT_KB if DEFAULT_KB in current_kbs else (current_kbs[0] if current_kbs else None),
                        )
                        
                        with gr.Row():
                            web_search_toggle = gr.Checkbox(
                                label="🌐 启用联网搜索",
                                value=True,
                                info="获取最新学术动态",
                                elem_classes="web-search-toggle"
                            )
                            table_format_toggle = gr.Checkbox(
                                label="📊 表格格式输出",
                                value=True,
                                info="使用Markdown表格展示结构化回答",
                                elem_classes="web-search-toggle"
                            )
                        
                        multi_hop_toggle = gr.Checkbox(
                            label="🔄 启用多跳推理",
                            value=False,
                            info="使用高级多跳推理机制（较慢但更全面）",
                            elem_classes="multi-hop-toggle"
                        )
                        kg_toggle = gr.Checkbox(
                            label="🧠 启用知识图谱(KG)",
                            value=False,
                            info="结合Neo4j图谱与RAG共同回答"
                        )
                        
                        with gr.Accordion("💡 查看本次回答的知识来源", open=True):
                            search_results_output = gr.Markdown(
                                label="知识来源详情",
                                elem_id="search-results",
                                value="等待提交问题...",
                                elem_classes="source-info"
                            )
                        
                    with gr.Column(scale=3):
                        gr.Markdown("### 💬 对话历史")
                        chatbot = gr.Chatbot(
                            elem_id="chatbot",
                            label="对话历史",
                            height=550,
                            elem_classes="qa-chatbot"
                        )
                        question_input = gr.Textbox(
                        label="输入学术相关问题",
                        placeholder="例如：什么是贪心算法？",
                        lines=2,
                        elem_id="question-input"
                    )
                
                with gr.Row(elem_classes="submit-row"):
                    submit_btn = gr.Button("提交问题", variant="primary", elem_classes="submit-btn")
                    clear_btn = gr.Button("清空输入", variant="secondary")
                    clear_history_btn = gr.Button("清空对话历史", variant="secondary", elem_classes="clear-history-btn")
                
                # 状态显示框
                status_box = gr.HTML(
                    value='<div class="status-box status-processing">准备就绪，等待您的问题</div>',
                    visible=True
                )
                
                gr.Examples(
                    examples=[
                        ["学习算法的过程中需要注意什么？"],
                        ["深度学习中正则化的方法有哪些？"],
                        ["如何构建一颗决策树？"],
                        ["怎样编译并使用 Orbbec SDK？"],
                        ["大模型的RAG有什么用？"]
                    ],
                    inputs=question_input,
                    label="示例问题（点击尝试）"
                )

            # 家长视图标签页（现在在最后）
            with gr.TabItem("家长视图", elem_id="parent-view-tab", elem_classes="theme-parent"):
                gr.Markdown("""### 📊 学生学习进度报告
                这是为家长提供的学生学习进展总览。系统会自动收集学生的学习数据，
                并由AI教育顾问生成个性化的进度报告和建议。
                """)
                
                with gr.Row():
                    with gr.Column():
                        gen_report_btn = gr.Button("📈 生成学习进度报告", variant="primary", size="lg")
                        refresh_report_btn = gr.Button("🔄 刷新数据", variant="secondary")
                
                # 学习统计显示
                with gr.Accordion("📌 学习统计数据", open=True):
                    stats_display = gr.Markdown(value="点击生成报告后显示统计数据...")
                
                # 报告显示区
                with gr.Accordion("📋 AI 教育顾问报告", open=True):
                    report_display = gr.HTML(value="<p style='text-align:center; color:#999;'>点击生成报告后显示内容...</p>")
                
                # 下载提示
                gr.Markdown("💡 **提示**：报告内容可以复制或截图分享给家长。")
                
                def run_generate_report():
                    report_md, stats = generate_parent_report()
                    # 格式化统计数据显示
                    if stats:
                        stats_md = f"""#### 📈 核心指标
                        - **任务完成度**：{stats['completion_rate']}% ({stats['completed_tasks']}/{stats['total_tasks']})
                        - **今日学习时长**：{stats['today_minutes']} 分钟
                        - **本周学习时长**：{stats['week_minutes']} 分钟
                        - **累计学习时长**：{stats['total_minutes']} 分钟  
                        - **笔记总数**：{stats['note_count']} 篇
                        - **错题记录**：{stats['wrong_count']} 道
                        - Easy：{stats['wrong_by_level'].get('easy', 0)} | Medium：{stats['wrong_by_level'].get('medium', 0)} | Hard：{stats['wrong_by_level'].get('hard', 0)} | 其他：{stats['wrong_by_level'].get('auto', 0)}
                        """
                    else:
                        stats_md = "暂无统计数据"
                    
                    return stats_md, report_md
                
                gen_report_btn.click(
                    fn=run_generate_report,
                    inputs=[],
                    outputs=[stats_display, report_display]
                )
                
                refresh_report_btn.click(
                    fn=run_generate_report,
                    inputs=[],
                    outputs=[stats_display, report_display]
                )
        
        # 学习看板按钮绑定
        add_task_btn.click(
            fn=add_task_action,
            inputs=[task_title_input, task_est_input],
            outputs=[tasks_markdown, task_select_dropdown, today_time_display, progress_html]
        )
        toggle_task_btn.click(
            fn=toggle_task_action,
            inputs=[task_select_dropdown],
            outputs=[tasks_markdown, task_select_dropdown, today_time_display, progress_html]
        )
        delete_task_btn.click(
            fn=delete_task_action,
            inputs=[task_select_dropdown],
            outputs=[tasks_markdown, task_select_dropdown, today_time_display, progress_html]
        )
        start_timer_btn.click(
            fn=start_timer_action,
            inputs=[],
            outputs=[timer_display, start_timer_btn, pause_timer_btn]
        )
        pause_timer_btn.click(
            fn=pause_timer_action,
            inputs=[],
            outputs=[timer_display, start_timer_btn, pause_timer_btn]
        )
        save_session_btn.click(
            fn=save_session_action,
            inputs=[],
            outputs=[tasks_markdown, task_select_dropdown, today_time_display, progress_html]
        )
        clear_today_btn.click(
            fn=clear_today_action,
            inputs=[],
            outputs=[tasks_markdown, task_select_dropdown, today_time_display, progress_html]
        )

        # ==================== 笔记助手回调函数 ====================
        
        def refresh_notes_list(kb_name):
            """刷新笔记列表"""
            if not kb_name:
                return gr.update(choices=[], value=None), "请先选择知识库", "", ""
            
            notes = load_notes(kb_name)
            if not notes:
                return gr.update(choices=[], value=None), "当前知识库暂无笔记", ""
            
            # 构建下拉选项：显示标题，值为ID
            choices = [(f"{note.get('title', '无标题')} ({note.get('last_modified', '未知时间')})", note['id']) 
                      for note in notes]
            return gr.update(choices=choices, value=None), f"已加载 {len(notes)} 条笔记", "", ""
        
        def load_selected_note(kb_name, note_id):
            """加载选中的笔记到编辑器"""
            if not kb_name or not note_id:
                return "", "", "", note_id, "请选择笔记", ""
            
            note = get_note_by_id(kb_name, note_id)
            if not note:
                return "", "", "", None, "❌ 笔记不存在"
            
            title = note.get('title', '')
            content = note.get('content', '')
            tags = ', '.join(note.get('tags', []))
            status = f"✅ 已加载笔记：{title}"
            
            # 同时返回渲染后的 Markdown 预览内容
            rendered = content or ""
            return title, content, tags, note_id, status, rendered
        
        def save_current_note(kb_name, note_id, title, content, tags):
            """保存当前笔记"""
            if not kb_name:
                return "❌ 请先选择知识库", note_id, gr.update()
            
            if not title.strip():
                return "❌ 笔记标题不能为空", note_id, gr.update()
            
            # 构建笔记对象
            note = {
                'title': title.strip(),
                'content': content.strip(),
                'tags': [tag.strip() for tag in tags.split(',') if tag.strip()],
            }
            
            # 如果有ID，说明是更新操作
            if note_id:
                note['id'] = note_id
            
            # 保存笔记
            result = save_note_to_kb(kb_name, note)
            
            # 刷新笔记列表
            notes = load_notes(kb_name)
            choices = [(f"{n.get('title', '无标题')} ({n.get('last_modified', '未知时间')})", n['id']) 
                      for n in notes]
            
            # 如果是新建笔记，获取新生成的ID
            if not note_id and notes:
                latest_note = max(notes, key=lambda x: x.get('last_modified', ''))
                note_id = latest_note['id']
            
            return f"✅ {result}", note_id, gr.update(choices=choices)
        
        def delete_current_note(kb_name, note_id):
            """删除当前笔记"""
            if not kb_name:
                return "❌ 请先选择知识库", None, "", "", "", gr.update()
            
            if not note_id:
                return "❌ 请先选择要删除的笔记", None, "", "", "", gr.update()
            
            result = delete_note_from_kb(kb_name, note_id)
            
            # 刷新笔记列表
            notes = load_notes(kb_name)
            choices = [(f"{n.get('title', '无标题')} ({n.get('last_modified', '未知时间')})", n['id']) 
                      for n in notes]
            
            return f"✅ {result}", None, "", "", "", gr.update(choices=choices, value=None)
        
        def clear_note_editor():
            """清空编辑器"""
            return "", "", "", None, "已清空编辑器", ""
        
        def new_note_action():
            """新建笔记：清空编辑器并重置ID"""
            return "", "", "", None, "✏️ 请输入新笔记内容", ""
        
        def refresh_notes_action(kb_name):
            """刷新笔记列表并重新加载笔记内容"""
            if not kb_name:
                return gr.update(choices=[], value=None), "请先选择知识库"
            
            notes = load_notes(kb_name)
            if not notes:
                return gr.update(choices=[], value=None), "当前知识库暂无笔记"
            
            choices = [(f"{note.get('title', '无标题')} ({note.get('last_modified', '未知时间')})", note['id']) 
                      for note in notes]
            return gr.update(choices=choices, value=None), f"✅ 已刷新，共 {len(notes)} 条笔记"
        
        # 文件预览相关函数
        def load_kb_files(kb_name):
            """加载知识库文件列表"""
            if not kb_name:
                return gr.update(choices=[], value=None)
            
            files = get_kb_files(kb_name)
            return gr.update(choices=files, value=None)
        
        def preview_file(kb_name, filename):
            """预览选中的文件内容"""
            if not kb_name or not filename:
                return "请选择文件", ""
            
            try:
                file_path = os.path.join(KB_BASE_DIR, kb_name, filename)
                
                # 获取文件信息
                file_size = os.path.getsize(file_path)
                file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path)).strftime('%Y-%m-%d %H:%M:%S')
                
                # 格式化文件大小
                if file_size < 1024:
                    size_str = f"{file_size} B"
                elif file_size < 1024 * 1024:
                    size_str = f"{file_size / 1024:.2f} KB"
                else:
                    size_str = f"{file_size / (1024 * 1024):.2f} MB"
                
                file_info = f"📄 文件名: {filename}\n📊 大小: {size_str}\n🕒 修改时间: {file_mtime}"
                
                # 检查文件扩展名
                text_extensions = ['.txt', '.md', '.py', '.json', '.xml', '.html', '.css', '.js', '.java', '.cpp', '.c', '.h', '.csv']
                file_ext = os.path.splitext(filename)[1].lower()
                
                if file_ext in text_extensions:
                    # 读取文本文件
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                        # 限制显示长度
                        if len(content) > 50000:
                            content = content[:50000] + "\n\n... (内容过长，已截断)"
                        return content, file_info
                elif file_ext == '.pdf':
                    # 提取PDF文本内容
                    try:
                        pdf_text = extract_text_from_pdf(file_path)
                        if pdf_text and pdf_text.strip():
                            # 限制显示长度
                            if len(pdf_text) > 50000:
                                pdf_text = pdf_text[:50000] + "\n\n... (内容过长，已截断)"
                            return f"📖 PDF文本内容:\n\n{pdf_text}", file_info
                        else:
                            return "❌ PDF文件为空或无法提取文本内容（可能是扫描版PDF）", file_info
                    except Exception as e:
                        return f"❌ PDF文本提取失败: {str(e)}\n\n提示：该PDF可能是扫描版或包含特殊格式", file_info
                else:
                    return f"不支持预览该文件类型 ({file_ext})，仅支持文本文件和PDF格式。", file_info
                    
            except Exception as e:
                return f"❌ 读取文件失败: {str(e)}", ""
        
        def open_file_with_system(kb_name, filename):
            """用系统默认程序打开文件（特别适用于PDF）"""
            if not kb_name or not filename:
                return "请先选择文件"
            
            try:
                import subprocess
                import platform
                
                file_path = os.path.join(KB_BASE_DIR, kb_name, filename)
                
                if not os.path.exists(file_path):
                    return f"❌ 文件不存在: {filename}"
                
                # 根据操作系统使用不同的打开命令
                system = platform.system()
                
                if system == 'Windows':
                    # Windows: 使用 os.startfile
                    os.startfile(file_path)
                elif system == 'Darwin':  # macOS
                    subprocess.run(['open', file_path], check=True)
                else:  # Linux
                    subprocess.run(['xdg-open', file_path], check=True)
                
                return f"✅ 已用系统默认程序打开: {filename}"
                
            except Exception as e:
                return f"❌ 打开文件失败: {str(e)}"
        
        
        # 学习看板按钮绑定
        def refresh_board():
            """刷新学习看板数据"""
            return _build_board_ui_state()
        
        add_task_btn.click(
            fn=add_task_action,
            inputs=[task_title_input, task_est_input],
            outputs=[tasks_markdown, task_select_dropdown, today_time_display, progress_html]
        )
        toggle_task_btn.click(
            fn=toggle_task_action,
            inputs=[task_select_dropdown],
            outputs=[tasks_markdown, task_select_dropdown, today_time_display, progress_html]
        )
        delete_task_btn.click(
            fn=delete_task_action,
            inputs=[task_select_dropdown],
            outputs=[tasks_markdown, task_select_dropdown, today_time_display, progress_html]
        )
        start_timer_btn.click(
            fn=start_timer_action,
            inputs=[],
            outputs=[timer_display, start_timer_btn, pause_timer_btn]
        )
        pause_timer_btn.click(
            fn=pause_timer_action,
            inputs=[],
            outputs=[timer_display, start_timer_btn, pause_timer_btn]
        )
        save_session_btn.click(
            fn=save_session_action,
            inputs=[],
            outputs=[tasks_markdown, task_select_dropdown, today_time_display, progress_html]
        )
        clear_today_btn.click(
            fn=clear_today_action,
            inputs=[],
            outputs=[tasks_markdown, task_select_dropdown, today_time_display, progress_html]
        )
        refresh_board_btn.click(
            fn=refresh_board,
            inputs=[],
            outputs=[tasks_markdown, task_select_dropdown, today_time_display, progress_html]
        )

        # 笔记助手事件绑定
        kb_dropdown_notes.change(
            fn=refresh_notes_list,
            inputs=[kb_dropdown_notes],
            outputs=[notes_dropdown, notes_status, note_content_input, note_preview_md]
        )
        
        notes_dropdown.change(
            fn=load_selected_note,
            inputs=[kb_dropdown_notes, notes_dropdown],
            outputs=[note_title_input, note_content_input, note_tags_input, current_note_id, notes_status, note_preview_md]
        )
        
        save_note_btn.click(
            fn=save_current_note,
            inputs=[kb_dropdown_notes, current_note_id, note_title_input, note_content_input, note_tags_input],
            outputs=[notes_status, current_note_id, notes_dropdown]
        )
        
        delete_note_btn.click(
            fn=delete_current_note,
            inputs=[kb_dropdown_notes, current_note_id],
            outputs=[notes_status, current_note_id, note_title_input, note_content_input, note_tags_input, notes_dropdown]
        )
        
        new_note_btn.click(
            fn=new_note_action,
            inputs=[],
            outputs=[note_title_input, note_content_input, note_tags_input, current_note_id, notes_status]
        )
        
        refresh_notes_btn.click(
            fn=refresh_notes_action,
            inputs=[kb_dropdown_notes],
            outputs=[notes_dropdown, notes_status]
        )
        
        clear_note_btn.click(
            fn=clear_note_editor,
            inputs=[],
            outputs=[note_title_input, note_content_input, note_tags_input, current_note_id, notes_status, note_preview_md]
        )
        
        # 文件预览事件绑定
        kb_dropdown_notes.change(
            fn=load_kb_files,
            inputs=[kb_dropdown_notes],
            outputs=[kb_files_dropdown]
        )
        
        kb_files_dropdown.change(
            fn=preview_file,
            inputs=[kb_dropdown_notes, kb_files_dropdown],
            outputs=[file_preview_text, file_info_text]
        )

        # Markdown 渲染与实时预览支持
        def render_markdown(content):
            if not content:
                return ""
            return content

        def live_preview(content, enabled):
            if enabled:
                return content or ""
            return ""

        preview_md_btn.click(
            fn=render_markdown,
            inputs=[note_content_input],
            outputs=[note_preview_md]
        )

        note_content_input.change(
            fn=live_preview,
            inputs=[note_content_input, live_preview_checkbox],
            outputs=[note_preview_md]
        )
        
        refresh_files_btn.click(
            fn=load_kb_files,
            inputs=[kb_dropdown_notes],
            outputs=[kb_files_dropdown]
        )
        
        open_file_btn.click(
            fn=open_file_with_system,
            inputs=[kb_dropdown_notes, kb_files_dropdown],
            outputs=[file_info_text]
        )

        # 创建知识库按钮功能
        create_kb_btn.click(
            fn=create_kb_and_refresh,
            inputs=[new_kb_name],
            outputs=[kb_status, kb_dropdown, kb_dropdown_chat]
        ).then(
            fn=lambda: "",  # 清空输入框
            inputs=[],
            outputs=[new_kb_name]
        )
        
        # 刷新知识库列表按钮功能
        refresh_kb_btn.click(
            fn=refresh_kb_list,
            inputs=[],
            outputs=[kb_dropdown, kb_dropdown_chat]
        )
        
        # 删除知识库按钮功能
        delete_kb_btn.click(
            fn=delete_kb_and_refresh,
            inputs=[kb_dropdown],
            outputs=[kb_status, kb_dropdown, kb_dropdown_chat]
        ).then(
            fn=update_kb_files_list,
            inputs=[kb_dropdown],
            outputs=[kb_files_list]
        )
        
        # 知识库选择变化时 - 管理界面
        kb_dropdown.change(
            fn=on_kb_change,
            inputs=[kb_dropdown],
            outputs=[kb_status, kb_files_list]
        ).then(
            fn=sync_kb_to_chat,
            inputs=[kb_dropdown],
            outputs=[kb_dropdown_chat]
        )
        
        # 知识库选择变化时 - 对话界面
        kb_dropdown_chat.change(
            fn=sync_chat_to_kb,
            inputs=[kb_dropdown_chat],
            outputs=[kb_dropdown, kb_files_list]
        )
        
        # 处理文件上传
        file_upload.upload(
            fn=process_upload_to_kb,
            inputs=[file_upload, kb_dropdown],
            outputs=[upload_status, kb_files_list]
        )
        
        # 为整个知识库构建知识图谱
        def run_build_kg_all(kb_name):
            if not kb_name:
                return "请先选择一个知识库"
            success, message = build_kg_for_entire_kb(kb_name)
            return message
        
        build_kg_all_btn.click(
            fn=run_build_kg_all,
            inputs=[kb_dropdown],
            outputs=[kg_build_all_status]
        )
        
        # 清空输入按钮功能
        clear_btn.click(
            fn=lambda: "",
            inputs=[],
            outputs=[question_input]
        )
        
        # 清空对话历史按钮功能
        def clear_history():
            """清空对话历史（消息格式：[{role, content}, ...]）"""
            return [], []
        
        clear_history_btn.click(
            fn=clear_history,
            inputs=[],
            outputs=[chatbot, chat_history_state]
        )
        
        # 提交按钮 - 开始流式处理
        def update_status(is_processing=True, is_error=False):
            if is_processing:
                return '<div class="status-box status-processing">正在处理您的问题...</div>'
            elif is_error:
                return '<div class="status-box status-error">处理过程中出现错误</div>'
            else:
                return '<div class="status-box status-success">回答已生成完毕</div>'
        
        # 处理问题并更新对话历史(连接前端与 RAG 流水线)
        def process_and_update_chat(question, kb_name, use_search, use_table_format, multi_hop, chat_history):
            if not question.strip():
                return chat_history, update_status(False, True), "等待提交问题..."
            
            try:
                # 首先更新聊天界面，显示用户问题
                chat_history.append([question, "正在思考..."])
                yield chat_history, update_status(True), f"开始处理您的问题，使用知识库: {kb_name}..."
                
                # 用于累积检索状态和答案
                last_search_display = ""
                last_answer = ""
                
                # 使用生成器进行流式处理(调用流式处理函数)
                for search_display, answer in process_question_with_reasoning(question, kb_name, use_search, use_table_format, multi_hop, chat_history[:-1]):
                    # 更新检索状态和答案
                    last_search_display = search_display
                    last_answer = answer
                    
                    # 更新聊天历史中的最后一条（当前的回答）
                    if chat_history:
                        chat_history[-1][1] = answer
                        yield chat_history, update_status(True), search_display
                
                # 处理完成，更新状态
                yield chat_history, update_status(False), last_search_display
                
            except Exception as e:
                # 发生错误时更新状态和聊天历史
                error_msg = f"处理问题时出错: {str(e)}"
                if chat_history:
                    chat_history[-1][1] = error_msg
                yield chat_history, update_status(False, True), f"### 错误\n{error_msg}"
        
        # 连接提交按钮
        def submit_with_optional_kg(question, kb_name, use_search, use_table, use_multi_hop, use_kg, chat_history):
            try:
                # 确保历史为消息列表格式
                if not isinstance(chat_history, list):
                    chat_history = []

                if use_kg:
                    answer, source_info = query_with_kg_enhancement(question, kb_name=kb_name, use_search=use_search, use_kg=True, use_table_format=use_table)
                    # 追加到消息历史：user -> assistant
                    if question:
                        chat_history.append({"role": "user", "content": str(question)})
                    if answer:
                        chat_history.append({"role": "assistant", "content": str(answer)})
                    status = '<div class="status-box status-success">回答已生成（KG增强）</div>'
                    return chat_history, status, source_info
                else:
                    # 不启用KG时，使用常规RAG（非流式，直接返回最终结果）
                    if not question.strip():
                        return chat_history, '<div class="status-box status-error">请输入问题</div>', ""
                    
                    # 调用常规RAG查询
                    answer = ask_question_parallel(question, kb_name, use_search, use_table, multi_hop=use_multi_hop)
                    if question:
                        chat_history.append({"role": "user", "content": str(question)})
                    if answer:
                        chat_history.append({"role": "assistant", "content": str(answer)})
                    status = '<div class="status-box status-success">回答已生成</div>'
                    return chat_history, status, f"### 📚 检索信息\n使用知识库: {kb_name}"
            except Exception as e:
                err = f"查询失败：{str(e)}"
                if question:
                    chat_history.append({"role": "user", "content": str(question)})
                chat_history.append({"role": "assistant", "content": err})
                return chat_history, '<div class="status-box status-error">查询失败</div>', f"### 错误\n{err}"

        submit_btn.click(
            fn=submit_with_optional_kg,
            inputs=[question_input, kb_dropdown_chat, web_search_toggle, table_format_toggle, multi_hop_toggle, kg_toggle, chat_history_state],
            outputs=[chatbot, status_box, search_results_output],
        ).then(
            fn=lambda: "",
            inputs=[],
            outputs=[question_input]
        ).then(
            fn=lambda h: h,
            inputs=[chatbot],
            outputs=[chat_history_state]
        )
        
        # 支持Enter键提交
        question_input.submit(
            fn=submit_with_optional_kg,
            inputs=[question_input, kb_dropdown_chat, web_search_toggle, table_format_toggle, multi_hop_toggle, kg_toggle, chat_history_state],
            outputs=[chatbot, status_box, search_results_output]
        ).then(
            fn=lambda: "",
            inputs=[],
            outputs=[question_input]
        ).then(
            fn=lambda h: h,
            inputs=[chatbot],
            outputs=[chat_history_state]
        )

    return demo

def launch_ui():
    """启动Gradio UI"""
    demo = build_ui()
    demo.launch(server_name="0.0.0.0", server_port=7860, share=True)

if __name__ == "__main__":
    launch_ui()
