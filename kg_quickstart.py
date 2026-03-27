"""
知识图谱快速入门示例
演示如何使用知识图谱功能
"""

from config import Config
from kg_construct import KnowledgeGraphBuilder
from neo4j_loader import Neo4jHandler

# ========== 配置检查 ==========
print("=" * 60)
print("知识图谱配置检查")
print("=" * 60)
print(f"Neo4j URI: {Config.neo4j_uri}")
print(f"Neo4j 用户名: {Config.neo4j_username}")
print(f"知识图谱已启用: {Config.kg_enabled}")
print(f"提取模型: {Config.kg_extract_model}")
print()

# ========== 示例1: 从文本提取三元组 ==========
print("=" * 60)
print("示例1: 从文本提取知识三元组")
print("=" * 60)

test_text = """
机器学习是人工智能的一个重要分支。深度学习是机器学习的一个子领域，
它使用神经网络来学习数据的表示。卷积神经网络（CNN）是一种常用的深度学习模型，
主要应用于图像识别和计算机视觉任务。循环神经网络（RNN）则擅长处理序列数据，
如自然语言处理和时间序列预测。
"""

try:
    builder = KnowledgeGraphBuilder()
    print("正在从文本提取三元组...")
    triples = builder.extract_triples_from_text(test_text)
    
    print(f"\n成功提取 {len(triples)} 个三元组：")
    for i, triple in enumerate(triples, 1):
        subject = triple['subject']['name']
        predicate = triple['predicate']
        obj = triple['object']['name']
        print(f"{i}. {subject} --[{predicate}]--> {obj}")
    
    # 保存到JSON
    output_path = "example_triples.json"
    builder.save_triples_to_json(triples, output_path)
    print(f"\n三元组已保存到: {output_path}")
    
except Exception as e:
    print(f"错误: {e}")
    import traceback
    traceback.print_exc()

print()

# ========== 示例2: 从用户问题提取实体 ==========
print("=" * 60)
print("示例2: 从问题中提取实体")
print("=" * 60)

questions = [
    "深度学习和机器学习有什么区别？",
    "如何使用卷积神经网络进行图像分类？",
    "循环神经网络在自然语言处理中的应用有哪些？"
]

try:
    builder = KnowledgeGraphBuilder()
    for question in questions:
        print(f"\n问题: {question}")
        entities = builder.extract_entities_from_query(question, max_entities=5)
        if entities:
            print("提取的实体:")
            for name, entity_type in entities:
                print(f"  - {name} ({entity_type})")
        else:
            print("  未提取到实体")
            
except Exception as e:
    print(f"错误: {e}")
    import traceback
    traceback.print_exc()

print()

# ========== 示例3: 连接Neo4j并加载数据 ==========
print("=" * 60)
print("示例3: 连接Neo4j并加载数据")
print("=" * 60)

try:
    # 检查是否有三元组文件
    import os
    if not os.path.exists("example_triples.json"):
        print("跳过：未找到example_triples.json文件")
        print("请先运行示例1生成三元组")
    else:
        print("正在连接Neo4j...")
        handler = Neo4jHandler()
        handler.connect()
        print("连接成功！")
        
        # 加载三元组
        import json
        with open("example_triples.json", 'r', encoding='utf-8') as f:
            triples = json.load(f)
        
        print(f"\n正在加载 {len(triples)} 个三元组到Neo4j...")
        success_count = handler.add_triples_batch(triples, batch_size=50)
        print(f"成功加载 {success_count} 个三元组")
        
        # 获取统计信息
        stats = handler.get_statistics()
        print(f"\n知识图谱统计:")
        print(f"  总节点数: {stats['node_count']}")
        print(f"  总关系数: {stats['relationship_count']}")
        
        if stats.get('node_types'):
            print(f"\n  节点类型分布:")
            for node_type, count in stats['node_types'][:5]:
                print(f"    - {node_type}: {count}")
        
        handler.close()
        print("\nNeo4j连接已关闭")
        
except Exception as e:
    print(f"错误: {e}")
    print("\n可能的原因:")
    print("1. Neo4j数据库未启动")
    print("2. 连接配置不正确")
    print("3. 用户名或密码错误")
    print("\n请检查config.py中的Neo4j配置")

print()

# ========== 示例4: 查询图谱 ==========
print("=" * 60)
print("示例4: 查询知识图谱")
print("=" * 60)

try:
    handler = Neo4jHandler()
    handler.connect()
    
    # 查询示例实体
    test_entities = [
        ("深度学习", "领域"),
        ("卷积神经网络", "模型")
    ]
    
    print(f"查询实体: {[name for name, _ in test_entities]}")
    results = handler.query_related_entities(test_entities, max_depth=2)
    
    if results['count'] > 0:
        print(f"\n找到 {results['count']} 条相关知识:")
        print("\n关系三元组:")
        for triple in results['triples'][:10]:  # 只显示前10条
            subject = triple['subject']['name']
            predicate = triple['predicate']
            obj = triple['object']['name']
            print(f"  {subject} --[{predicate}]--> {obj}")
        
        if results['count'] > 10:
            print(f"  ... 还有 {results['count'] - 10} 条")
        
        # 格式化为文本上下文
        context = handler.format_kg_context(results)
        print("\n格式化的上下文:")
        print(context)
    else:
        print("未找到相关知识")
        print("提示：请先运行示例3加载数据到Neo4j")
    
    handler.close()
    
except Exception as e:
    print(f"错误: {e}")
    print("请确保Neo4j已启动并且已加载数据")

print()

# ========== 完成 ==========
print("=" * 60)
print("示例运行完成！")
print("=" * 60)
print("\n下一步:")
print("1. 在config.py中配置你的Neo4j连接信息")
print("2. 启动Neo4j数据库")
print("3. 运行: python kg_quickstart.py")
print("4. 查看 KG使用指南.md 了解更多功能")
print("5. 在主程序中使用 query_with_kg_enhancement() 进行增强查询")
