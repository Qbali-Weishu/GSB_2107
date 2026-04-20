import os
from data_generator import UserBehaviorDataGenerator
from analytics_engine import AnalyticsEngine
from visualizer import FunnelVisualizer

def main():
    print("="*60)
    print("电商用户行为分析工具包")
    print("="*60)
    
    print("\n[1/6] 检测系统字体...")
    available_fonts = FunnelVisualizer.list_available_chinese_fonts()
    if available_fonts:
        print(f"   可用中文字体: {', '.join(available_fonts)}")
    else:
        print("   警告: 未检测到中文字体，图表中文可能显示异常")
    
    print("\n[2/6] 生成模拟数据...")
    generator = UserBehaviorDataGenerator(num_products=30, num_users=500, seed=42)
    generator.save_to_csv('user_behavior_logs.csv')
    
    print("\n[3/6] 加载数据并进行分析...")
    engine = AnalyticsEngine(weakness_threshold=0.2)
    engine.set_product_names(generator.get_product_names_dict())
    df = engine.load_data('user_behavior_logs.csv')
    
    print("\n[4/6] 计算商品转化率指标...")
    metrics = engine.calculate_product_metrics(df)
    
    print("\n全站平均指标:")
    print(f"  - 总访问量: {engine.site_average['total_visits']}")
    print(f"  - 跳出率: {engine.site_average['bounce_rate']*100:.2f}%")
    print(f"  - 加购率: {engine.site_average['add_to_cart_rate']*100:.2f}%")
    print(f"  - 结算发起率: {engine.site_average['checkout_rate']*100:.2f}%")
    print(f"  - 支付完成率: {engine.site_average['payment_rate']*100:.2f}%")
    
    print("\n全站漏斗实际统计数:")
    site_funnel = engine.get_funnel_data()
    print(f"  - 详情页: {site_funnel['product_detail']}人")
    print(f"  - 购物车: {site_funnel['cart']}人")
    print(f"  - 结算页: {site_funnel['checkout']}人")
    print(f"  - 支付完成: {site_funnel['payment_complete']}人")
    
    print("\n各档商品平均加购率:")
    hot_products = [m for m in metrics.values() if '爆款' in m.product_name]
    good_products = [m for m in metrics.values() if '优质' in m.product_name]
    normal_products = [m for m in metrics.values() if '普通' in m.product_name]
    problem_products = [m for m in metrics.values() if '问题' in m.product_name]
    
    if hot_products:
        avg_hot = sum(m.add_to_cart_rate for m in hot_products) / len(hot_products)
        print(f"  - 爆款商品 (预期70%): {avg_hot*100:.2f}%")
    if good_products:
        avg_good = sum(m.add_to_cart_rate for m in good_products) / len(good_products)
        print(f"  - 优质商品 (预期55%): {avg_good*100:.2f}%")
    if normal_products:
        avg_normal = sum(m.add_to_cart_rate for m in normal_products) / len(normal_products)
        print(f"  - 普通商品 (预期40%): {avg_normal*100:.2f}%")
    if problem_products:
        avg_problem = sum(m.add_to_cart_rate for m in problem_products) / len(problem_products)
        print(f"  - 问题商品 (预期20%): {avg_problem*100:.2f}%")
    
    print("\n[5/6] 识别短板商品 (过滤访问量<30的商品)...")
    weaknesses = engine.identify_weakness_products(min_visits=30, filter_low_volume=True)
    
    merged_weaknesses = engine.merge_weakness_products(weaknesses)
    
    print(f"\n共识别到 {len(weaknesses)} 个短板环节，合并为 {len(merged_weaknesses)} 个商品")
    
    if merged_weaknesses:
        print("\nTop 5 短板商品 (合并后):")
        print("-"*60)
        for i, mw in enumerate(merged_weaknesses[:5], 1):
            stages_str = ", ".join(mw.weak_stages)
            print(f"\n{i}. 商品 {mw.product_id} ({mw.product_name})")
            print(f"   总访问量: {mw.total_visits}次")
            print(f"   薄弱环节: {stages_str}")
            print(f"   主要优化建议: {mw.primary_suggestion}")
            print(f"   详细信息:")
            for detail in mw.stage_details:
                print(f"     - {detail['stage']}: 当前{detail['current_rate']*100:.1f}% vs 全站{detail['site_average']*100:.1f}% (差距{detail['gap']*100:.1f}%)")
    
    print("\n[6/6] 生成漏斗图...")
    visualizer = FunnelVisualizer()
    print(f"   当前使用字体: {visualizer.current_font}")
    
    visualizer.create_funnel_chart(
        funnel_data=site_funnel,
        title="全站平均转化漏斗",
        color=visualizer.COLORS['site'],
        output_path='site_funnel.png'
    )
    print(f"   - 全站漏斗图已保存: site_funnel.png")
    
    if merged_weaknesses:
        weakest = merged_weaknesses[0]
        product_funnel = engine.get_funnel_data(weakest.product_id)
        
        visualizer.create_comparison_funnel(
            site_funnel=site_funnel,
            product_funnel=product_funnel,
            product_name=weakest.product_name,
            output_path='funnel_comparison.png'
        )
        print(f"   - 漏斗对比图已保存: funnel_comparison.png")
    
    visualizer.create_funnel_summary(
        engine=engine,
        top_n_products=5,
        output_path='funnel_summary.png'
    )
    print(f"   - 汇总漏斗图已保存: funnel_summary.png")
    
    print("\n导出分析结果...")
    engine.export_results('analysis', merge_weaknesses=True)
    
    print("\n" + "="*60)
    print("分析完成!")
    print("="*60)
    print("\n生成的文件:")
    print("  - user_behavior_logs.csv: 用户行为日志数据")
    print("  - site_funnel.png: 全站平均转化漏斗图")
    print("  - funnel_comparison.png: 漏斗对比图（短板商品 vs 全站平均）")
    print("  - funnel_summary.png: 汇总漏斗图（Top 5 商品，统一缩放比例）")
    print("  - analysis_product_metrics.csv: 各商品详细指标")
    print("  - analysis_merged_weakness.csv: 合并后的短板商品清单")


if __name__ == "__main__":
    main()
