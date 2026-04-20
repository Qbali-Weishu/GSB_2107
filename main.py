import os
from data_generator import UserBehaviorDataGenerator
from analytics_engine import AnalyticsEngine
from visualizer import FunnelVisualizer

def main():
    print("="*60)
    print("电商用户行为分析工具包")
    print("="*60)
    
    print("\n[1/5] 生成模拟数据...")
    generator = UserBehaviorDataGenerator(num_products=30, num_users=500)
    generator.save_to_csv('user_behavior_logs.csv')
    
    print("\n[2/5] 加载数据并进行分析...")
    engine = AnalyticsEngine(weakness_threshold=0.2)
    df = engine.load_data('user_behavior_logs.csv')
    
    print("\n[3/5] 计算商品转化率指标...")
    metrics = engine.calculate_product_metrics(df)
    
    print("\n全站平均指标:")
    print(f"  - 总访问量: {engine.site_average['total_visits']}")
    print(f"  - 跳出率: {engine.site_average['bounce_rate']*100:.2f}%")
    print(f"  - 加购率: {engine.site_average['add_to_cart_rate']*100:.2f}%")
    print(f"  - 结算发起率: {engine.site_average['checkout_rate']*100:.2f}%")
    print(f"  - 支付完成率: {engine.site_average['payment_rate']*100:.2f}%")
    
    print("\n[4/5] 识别短板商品...")
    weaknesses = engine.identify_weakness_products()
    
    print(f"\n共识别到 {len(weaknesses)} 个短板商品环节")
    
    if weaknesses:
        print("\nTop 5 短板商品:")
        print("-"*60)
        for i, w in enumerate(weaknesses[:5], 1):
            print(f"\n{i}. 商品 {w.product_id} ({w.product_name})")
            print(f"   薄弱环节: {w.weak_stage}")
            print(f"   当前转化率: {w.current_rate*100:.2f}%")
            print(f"   全站平均: {w.site_average*100:.2f}%")
            print(f"   差距: {w.gap_percentage*100:.2f}%")
            print(f"   优化建议: {w.suggestion}")
    
    print("\n[5/5] 生成漏斗图...")
    visualizer = FunnelVisualizer()
    
    site_funnel = engine.get_funnel_data()
    
    if weaknesses:
        weakest = weaknesses[0]
        product_funnel = engine.get_funnel_data(weakest.product_id)
        
        visualizer.create_horizontal_funnel_comparison(
            site_funnel=site_funnel,
            product_funnel=product_funnel,
            product_name=f"商品_{weakest.product_id}",
            output_path='funnel_comparison.png',
            show_plot=False
        )
        print(f"   - 漏斗对比图已保存: funnel_comparison.png")
    
    visualizer.create_funnel_summary(
        engine=engine,
        top_n_products=5,
        output_path='funnel_summary.png'
    )
    print(f"   - 汇总漏斗图已保存: funnel_summary.png")
    
    print("\n导出分析结果...")
    engine.export_results('analysis')
    print(f"   - 商品指标: analysis_product_metrics.csv")
    print(f"   - 短板商品: analysis_weakness_products.csv")
    
    print("\n" + "="*60)
    print("分析完成!")
    print("="*60)
    print("\n生成的文件:")
    print("  - user_behavior_logs.csv: 用户行为日志数据")
    print("  - funnel_comparison.png: 漏斗对比图（短板商品 vs 全站平均）")
    print("  - funnel_summary.png: 汇总漏斗图（Top 5 商品）")
    print("  - analysis_product_metrics.csv: 各商品详细指标")
    print("  - analysis_weakness_products.csv: 短板商品清单及建议")


if __name__ == "__main__":
    main()
