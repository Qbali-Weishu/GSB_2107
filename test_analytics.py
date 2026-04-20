import unittest
import pandas as pd
import numpy as np
import os
import tempfile
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
from data_generator import UserBehaviorDataGenerator
from analytics_engine import AnalyticsEngine, ProductMetrics, WeaknessProduct
from visualizer import FunnelVisualizer


class TestDataGenerator(unittest.TestCase):
    def setUp(self):
        self.generator = UserBehaviorDataGenerator(num_products=30, num_users=500, seed=42)
    
    def test_product_creation_with_variance(self):
        products = self.generator.products
        self.assertEqual(len(products), 30)
        
        for i in range(5):
            self.assertEqual(products[i]['bounce_rate'], 0.15)
            self.assertEqual(products[i]['add_to_cart_rate'], 0.70)
            self.assertEqual(products[i]['name'], f'爆款商品_{i+1}')
        
        for i in range(5, 10):
            self.assertEqual(products[i]['bounce_rate'], 0.25)
            self.assertEqual(products[i]['add_to_cart_rate'], 0.55)
            self.assertEqual(products[i]['name'], f'优质商品_{i+1}')
        
        for i in range(10, 20):
            self.assertEqual(products[i]['bounce_rate'], 0.40)
            self.assertEqual(products[i]['add_to_cart_rate'], 0.40)
            self.assertEqual(products[i]['name'], f'普通商品_{i+1}')
        
        for i in range(20, 30):
            self.assertEqual(products[i]['bounce_rate'], 0.65)
            self.assertEqual(products[i]['add_to_cart_rate'], 0.20)
            self.assertEqual(products[i]['name'], f'问题商品_{i+1}')
    
    def test_product_name_methods(self):
        products = self.generator.products
        
        name_dict = self.generator.get_product_names_dict()
        self.assertEqual(len(name_dict), 30)
        self.assertEqual(name_dict[1], '爆款商品_1')
        self.assertEqual(name_dict[30], '问题商品_30')
        
        self.assertEqual(self.generator.get_product_name(1), '爆款商品_1')
        self.assertEqual(self.generator.get_product_name(10), '优质商品_10')
        self.assertEqual(self.generator.get_product_name(999), '商品_999')
    
    def test_generate_data_structure(self):
        df = self.generator.generate_data()
        
        required_columns = ['user_id', 'product_id', 'page_type', 'timestamp']
        for col in required_columns:
            self.assertIn(col, df.columns)
        
        valid_page_types = ['product_detail', 'cart', 'checkout', 'payment_complete']
        for page_type in df['page_type'].unique():
            self.assertIn(page_type, valid_page_types)
        
        self.assertGreaterEqual(df['user_id'].nunique(), 500)
        self.assertEqual(df['product_id'].nunique(), 30)
    
    def test_data_distribution_by_category(self):
        generator = UserBehaviorDataGenerator(num_products=30, num_users=2000, seed=123)
        df = generator.generate_data()
        
        engine = AnalyticsEngine()
        engine.set_product_names(generator.get_product_names_dict())
        metrics = engine.calculate_product_metrics(df)
        
        hot_products = [m for m in metrics.values() if m.product_name.startswith('爆款')]
        good_products = [m for m in metrics.values() if m.product_name.startswith('优质')]
        normal_products = [m for m in metrics.values() if m.product_name.startswith('普通')]
        problem_products = [m for m in metrics.values() if m.product_name.startswith('问题')]
        
        self.assertEqual(len(hot_products), 5)
        self.assertEqual(len(good_products), 5)
        self.assertEqual(len(normal_products), 10)
        self.assertEqual(len(problem_products), 10)
        
        hot_add_rates = [m.add_to_cart_rate for m in hot_products]
        good_add_rates = [m.add_to_cart_rate for m in good_products]
        normal_add_rates = [m.add_to_cart_rate for m in normal_products]
        problem_add_rates = [m.add_to_cart_rate for m in problem_products]
        
        print(f"\n加购率分布验证:")
        print(f"  爆款商品平均加购率: {np.mean(hot_add_rates)*100:.2f}% (预期约70%)")
        print(f"  优质商品平均加购率: {np.mean(good_add_rates)*100:.2f}% (预期约55%)")
        print(f"  普通商品平均加购率: {np.mean(normal_add_rates)*100:.2f}% (预期约40%)")
        print(f"  问题商品平均加购率: {np.mean(problem_add_rates)*100:.2f}% (预期约20%)")
        
        self.assertGreater(np.mean(hot_add_rates), np.mean(good_add_rates))
        self.assertGreater(np.mean(good_add_rates), np.mean(normal_add_rates))
        self.assertGreater(np.mean(normal_add_rates), np.mean(problem_add_rates))
        
        for m in metrics.values():
            self.assertLess(m.add_to_cart_rate, 1.0)
            self.assertGreaterEqual(m.add_to_cart_rate, 0.0)
    
    def test_add_to_cart_rate_not_100_percent(self):
        generator = UserBehaviorDataGenerator(num_products=30, num_users=1000, seed=456)
        df = generator.generate_data()
        
        engine = AnalyticsEngine()
        engine.set_product_names(generator.get_product_names_dict())
        metrics = engine.calculate_product_metrics(df)
        
        for product_id, m in metrics.items():
            if m.total_visits > 10:
                self.assertLess(m.add_to_cart_rate, 0.99, 
                    f"商品 {product_id} 加购率接近100% ({m.add_to_cart_rate*100:.2f}%)，这是错误的")
        
        site_add_rate = engine.site_average['add_to_cart_rate']
        print(f"\n全站加购率: {site_add_rate*100:.2f}%")
        self.assertLess(site_add_rate, 0.99)
        self.assertGreater(site_add_rate, 0.01)
    
    def test_save_to_csv(self):
        with tempfile.NamedTemporaryFile(suffix='.csv', delete=False) as f:
            temp_path = f.name
        
        try:
            self.generator.save_to_csv(temp_path)
            self.assertTrue(os.path.exists(temp_path))
            
            df_loaded = pd.read_csv(temp_path)
            self.assertGreater(len(df_loaded), 0)
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)
    
    def test_seed_reproducibility(self):
        gen1 = UserBehaviorDataGenerator(num_products=30, num_users=200, seed=12345)
        df1 = gen1.generate_data()
        
        gen2 = UserBehaviorDataGenerator(num_products=30, num_users=200, seed=12345)
        df2 = gen2.generate_data()
        
        self.assertEqual(len(df1), len(df2))
        self.assertEqual(df1['user_id'].nunique(), df2['user_id'].nunique())


class TestAnalyticsEngine(unittest.TestCase):
    def setUp(self):
        self.engine = AnalyticsEngine(weakness_threshold=0.2)
        
        test_data = [
            {'user_id': 1, 'product_id': 1, 'page_type': 'product_detail', 'timestamp': '2024-01-01 10:00:00'},
            {'user_id': 1, 'product_id': 1, 'page_type': 'cart', 'timestamp': '2024-01-01 10:05:00'},
            {'user_id': 2, 'product_id': 1, 'page_type': 'product_detail', 'timestamp': '2024-01-01 11:00:00'},
            {'user_id': 3, 'product_id': 1, 'page_type': 'product_detail', 'timestamp': '2024-01-01 12:00:00'},
            {'user_id': 3, 'product_id': 1, 'page_type': 'cart', 'timestamp': '2024-01-01 12:02:00'},
            {'user_id': 3, 'product_id': 1, 'page_type': 'checkout', 'timestamp': '2024-01-01 12:05:00'},
            {'user_id': 3, 'product_id': 1, 'page_type': 'payment_complete', 'timestamp': '2024-01-01 12:07:00'},
            
            {'user_id': 4, 'product_id': 2, 'page_type': 'product_detail', 'timestamp': '2024-01-01 13:00:00'},
            {'user_id': 5, 'product_id': 2, 'page_type': 'product_detail', 'timestamp': '2024-01-01 14:00:00'},
            {'user_id': 5, 'product_id': 2, 'page_type': 'cart', 'timestamp': '2024-01-01 14:03:00'},
            {'user_id': 5, 'product_id': 2, 'page_type': 'checkout', 'timestamp': '2024-01-01 14:06:00'},
        ]
        
        self.test_df = pd.DataFrame(test_data)
    
    def test_calculate_bounce_rate(self):
        product_names = {1: '测试商品1', 2: '测试商品2'}
        self.engine.set_product_names(product_names)
        metrics = self.engine.calculate_product_metrics(self.test_df)
        
        self.assertIn(1, metrics)
        self.assertIn(2, metrics)
        
        product1 = metrics[1]
        self.assertEqual(product1.total_visits, 3)
        self.assertEqual(product1.bounce_count, 1)
        self.assertAlmostEqual(product1.bounce_rate, 1/3, places=4)
        
        product2 = metrics[2]
        self.assertEqual(product2.total_visits, 2)
        self.assertEqual(product2.bounce_count, 1)
        self.assertAlmostEqual(product2.bounce_rate, 0.5, places=4)
    
    def test_calculate_add_to_cart_rate(self):
        product_names = {1: '测试商品1', 2: '测试商品2'}
        self.engine.set_product_names(product_names)
        metrics = self.engine.calculate_product_metrics(self.test_df)
        
        product1 = metrics[1]
        self.assertEqual(product1.total_visits, 3)
        self.assertEqual(product1.add_to_cart_count, 2)
        self.assertAlmostEqual(product1.add_to_cart_rate, 2/3, places=4)
        
        product2 = metrics[2]
        self.assertEqual(product2.total_visits, 2)
        self.assertEqual(product2.add_to_cart_count, 1)
        self.assertAlmostEqual(product2.add_to_cart_rate, 0.5, places=4)
    
    def test_calculate_checkout_rate(self):
        product_names = {1: '测试商品1', 2: '测试商品2'}
        self.engine.set_product_names(product_names)
        metrics = self.engine.calculate_product_metrics(self.test_df)
        
        product1 = metrics[1]
        self.assertEqual(product1.add_to_cart_count, 2)
        self.assertEqual(product1.checkout_count, 1)
        self.assertAlmostEqual(product1.checkout_rate, 0.5, places=4)
        
        product2 = metrics[2]
        self.assertEqual(product2.add_to_cart_count, 1)
        self.assertEqual(product2.checkout_count, 1)
        self.assertAlmostEqual(product2.checkout_rate, 1.0, places=4)
    
    def test_calculate_payment_rate(self):
        product_names = {1: '测试商品1', 2: '测试商品2'}
        self.engine.set_product_names(product_names)
        metrics = self.engine.calculate_product_metrics(self.test_df)
        
        product1 = metrics[1]
        self.assertEqual(product1.checkout_count, 1)
        self.assertEqual(product1.payment_count, 1)
        self.assertAlmostEqual(product1.payment_rate, 1.0, places=4)
        
        product2 = metrics[2]
        self.assertEqual(product2.checkout_count, 1)
        self.assertEqual(product2.payment_count, 0)
        self.assertAlmostEqual(product2.payment_rate, 0.0, places=4)
    
    def test_product_names_integration(self):
        product_names = {1: '我的商品A', 2: '我的商品B'}
        self.engine.set_product_names(product_names)
        metrics = self.engine.calculate_product_metrics(self.test_df)
        
        self.assertEqual(metrics[1].product_name, '我的商品A')
        self.assertEqual(metrics[2].product_name, '我的商品B')
    
    def test_site_average_calculation(self):
        metrics = self.engine.calculate_product_metrics(self.test_df)
        
        self.assertIsNotNone(self.engine.site_average)
        self.assertEqual(self.engine.site_average['total_visits'], 5)
        
        expected_bounce = 2/5
        self.assertAlmostEqual(self.engine.site_average['bounce_rate'], expected_bounce, places=4)
        
        expected_add_to_cart = 3/5
        self.assertAlmostEqual(self.engine.site_average['add_to_cart_rate'], expected_add_to_cart, places=4)
    
    def test_get_funnel_data_uses_actual_counts(self):
        metrics = self.engine.calculate_product_metrics(self.test_df)
        
        site_funnel = self.engine.get_funnel_data()
        self.assertEqual(site_funnel['product_detail'], 5)
        self.assertEqual(site_funnel['cart'], 3)
        self.assertEqual(site_funnel['checkout'], 2)
        self.assertEqual(site_funnel['payment_complete'], 1)
        
        product_funnel = self.engine.get_funnel_data(1)
        self.assertEqual(product_funnel['product_detail'], 3)
        self.assertEqual(product_funnel['cart'], 2)
        self.assertEqual(product_funnel['checkout'], 1)
        self.assertEqual(product_funnel['payment_complete'], 1)
        
        self.assertIsNotNone(self.engine.site_funnel_actual)
        self.assertEqual(self.engine.site_funnel_actual, site_funnel)
        
        with self.assertRaises(ValueError):
            self.engine.get_funnel_data(999)
    
    def test_identify_weakness_products(self):
        self.engine.calculate_product_metrics(self.test_df)
        weaknesses = self.engine.identify_weakness_products()
        
        self.assertIsInstance(weaknesses, list)
        
        for w in weaknesses:
            self.assertIsInstance(w, WeaknessProduct)
            self.assertIn(w.weak_stage, ['跳出率', '加购率', '结算发起率', '支付完成率'])
    
    def test_weakness_threshold(self):
        strict_engine = AnalyticsEngine(weakness_threshold=0.01)
        strict_engine.calculate_product_metrics(self.test_df)
        weaknesses_strict = strict_engine.identify_weakness_products()
        
        lenient_engine = AnalyticsEngine(weakness_threshold=0.99)
        lenient_engine.calculate_product_metrics(self.test_df)
        weaknesses_lenient = lenient_engine.identify_weakness_products()
        
        self.assertGreaterEqual(len(weaknesses_strict), len(weaknesses_lenient))
    
    def test_low_volume_filter(self):
        self.engine.calculate_product_metrics(self.test_df)
        
        weaknesses_filtered = self.engine.identify_weakness_products(min_visits=10, filter_low_volume=True)
        weaknesses_unfiltered = self.engine.identify_weakness_products(min_visits=10, filter_low_volume=False)
        
        print(f"\n过滤前短板数: {len(weaknesses_unfiltered)}")
        print(f"过滤后短板数: {len(weaknesses_filtered)}")
        
        self.assertGreaterEqual(len(weaknesses_unfiltered), len(weaknesses_filtered))
    
    def test_payment_rate_without_checkout(self):
        test_data_no_checkout = []
        for i in range(1, 10):
            test_data_no_checkout.append({
                'user_id': i,
                'product_id': 100,
                'page_type': 'product_detail',
                'timestamp': f'2024-01-01 {10+i}:00:00'
            })
            test_data_no_checkout.append({
                'user_id': i,
                'product_id': 100,
                'page_type': 'cart',
                'timestamp': f'2024-01-01 {10+i}:05:00'
            })
        
        df_no_checkout = pd.DataFrame(test_data_no_checkout)
        
        engine = AnalyticsEngine(weakness_threshold=0.01)
        engine.set_product_names({100: '测试商品_无结算'})
        engine.calculate_product_metrics(df_no_checkout)
        
        weaknesses = engine.identify_weakness_products(filter_low_volume=False)
        
        payment_weaknesses = [w for w in weaknesses if w.weak_stage == '支付完成率']
        
        print(f"\n无结算页访问时的支付短板数: {len(payment_weaknesses)}")
        
        self.assertEqual(len(payment_weaknesses), 0, 
            "没有用户进入结算页时，不应该报告支付完成率短板")
    
    def test_merge_weakness_products(self):
        test_data_multiple = []
        for i in range(1, 50):
            test_data_multiple.append({
                'user_id': i,
                'product_id': 200,
                'page_type': 'product_detail',
                'timestamp': f'2024-01-01 {10}:00:00'
            })
        
        df_multiple = pd.DataFrame(test_data_multiple)
        
        engine = AnalyticsEngine(weakness_threshold=0.01)
        engine.set_product_names({200: '测试商品_多短板'})
        engine.calculate_product_metrics(df_multiple)
        
        weaknesses = engine.identify_weakness_products(filter_low_volume=False)
        merged = engine.merge_weakness_products(weaknesses)
        
        print(f"\n原始短板数: {len(weaknesses)}")
        print(f"合并后商品数: {len(merged)}")
        
        if merged:
            self.assertEqual(merged[0].product_id, 200)
            self.assertGreater(len(merged[0].weak_stages), 0)
            self.assertIsNotNone(merged[0].primary_suggestion)


class TestFunnelVisualizer(unittest.TestCase):
    def setUp(self):
        self.visualizer = FunnelVisualizer()
        
        self.site_funnel = {
            'product_detail': 1000,
            'cart': 600,
            'checkout': 400,
            'payment_complete': 350
        }
        
        self.product_funnel = {
            'product_detail': 100,
            'cart': 40,
            'checkout': 20,
            'payment_complete': 15
        }
    
    def test_font_detection(self):
        available_fonts = FunnelVisualizer.list_available_chinese_fonts()
        self.assertIsInstance(available_fonts, list)
        
        print(f"\n系统可用中文字体: {available_fonts}")
        
        self.assertIsNotNone(self.visualizer.current_font)
        print(f"当前使用字体: {self.visualizer.current_font}")
    
    def test_custom_font(self):
        available = FunnelVisualizer.list_available_chinese_fonts()
        if available:
            custom_viz = FunnelVisualizer(font_name=available[0])
            self.assertEqual(custom_viz.current_font, available[0])
    
    def test_churn_data_calculation(self):
        churn_data = self.visualizer._calculate_churn_data(self.site_funnel)
        
        self.assertEqual(len(churn_data), 4)
        self.assertEqual(churn_data[0]['stage'], 'product_detail')
        self.assertEqual(churn_data[0]['count'], 1000)
        self.assertEqual(churn_data[0]['churn_count'], 0)
        
        self.assertEqual(churn_data[1]['stage'], 'cart')
        self.assertEqual(churn_data[1]['count'], 600)
        self.assertEqual(churn_data[1]['churn_count'], 400)
        self.assertEqual(churn_data[1]['churn_rate'], 0.4)
        
        print(f"\n流失数据计算验证:")
        for d in churn_data:
            print(f"  {d['stage_name']}: {d['count']}人, 流失{d.get('churn_count', 0)}人")
    
    def test_create_funnel_chart(self):
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            temp_path = f.name
        
        try:
            fig = self.visualizer.create_funnel_chart(
                funnel_data=self.site_funnel,
                title="测试漏斗图",
                output_path=temp_path,
                show_plot=False
            )
            
            self.assertIsNotNone(fig)
            self.assertTrue(os.path.exists(temp_path))
            
            file_size = os.path.getsize(temp_path)
            self.assertGreater(file_size, 0)
            print(f"\n漏斗图文件大小: {file_size} 字节")
            
        finally:
            plt.close('all')
            if os.path.exists(temp_path):
                os.remove(temp_path)
    
    def test_create_comparison_funnel(self):
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            temp_path = f.name
        
        try:
            fig = self.visualizer.create_comparison_funnel(
                site_funnel=self.site_funnel,
                product_funnel=self.product_funnel,
                product_name="测试商品",
                output_path=temp_path,
                show_plot=False
            )
            
            self.assertIsNotNone(fig)
            self.assertTrue(os.path.exists(temp_path))
            
            file_size = os.path.getsize(temp_path)
            self.assertGreater(file_size, 0)
            print(f"\n对比漏斗图文件大小: {file_size} 字节")
            
        finally:
            plt.close('all')
            if os.path.exists(temp_path):
                os.remove(temp_path)
    
    def test_create_horizontal_funnel_comparison(self):
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            temp_path = f.name
        
        try:
            fig = self.visualizer.create_horizontal_funnel_comparison(
                site_funnel=self.site_funnel,
                product_funnel=self.product_funnel,
                product_name="测试商品",
                output_path=temp_path,
                show_plot=False
            )
            
            self.assertIsNotNone(fig)
            self.assertTrue(os.path.exists(temp_path))
            
            file_size = os.path.getsize(temp_path)
            self.assertGreater(file_size, 0)
            
        finally:
            plt.close('all')
            if os.path.exists(temp_path):
                os.remove(temp_path)
    
    def test_stage_names_translation(self):
        expected_names = {
            'product_detail': '商品详情页',
            'cart': '购物车',
            'checkout': '结算页',
            'payment_complete': '支付完成'
        }
        
        for key, expected in expected_names.items():
            self.assertEqual(self.visualizer.STAGE_NAMES[key], expected)


class TestEndToEnd(unittest.TestCase):
    def test_full_workflow(self):
        generator = UserBehaviorDataGenerator(num_products=30, num_users=500, seed=999)
        
        with tempfile.TemporaryDirectory() as temp_dir:
            data_path = os.path.join(temp_dir, 'test_logs.csv')
            generator.save_to_csv(data_path)
            
            engine = AnalyticsEngine(weakness_threshold=0.2)
            engine.set_product_names(generator.get_product_names_dict())
            df = engine.load_data(data_path)
            
            metrics = engine.calculate_product_metrics(df)
            self.assertGreater(len(metrics), 0)
            
            for pid, m in metrics.items():
                self.assertIn('商品', m.product_name)
            
            weaknesses = engine.identify_weakness_products()
            self.assertIsInstance(weaknesses, list)
            
            engine.export_results(os.path.join(temp_dir, 'analysis'))
            self.assertTrue(os.path.exists(os.path.join(temp_dir, 'analysis_product_metrics.csv')))
            
            visualizer = FunnelVisualizer()
            site_funnel = engine.get_funnel_data()
            
            self.assertEqual(site_funnel, engine.site_funnel_actual)
            
            if engine.product_metrics:
                first_product_id = list(engine.product_metrics.keys())[0]
                product_funnel = engine.get_funnel_data(first_product_id)
                
                funnel_path = os.path.join(temp_dir, 'funnel.png')
                visualizer.create_horizontal_funnel_comparison(
                    site_funnel=site_funnel,
                    product_funnel=product_funnel,
                    product_name=f"商品_{first_product_id}",
                    output_path=funnel_path,
                    show_plot=False
                )
                
                self.assertTrue(os.path.exists(funnel_path))
                
                summary_path = os.path.join(temp_dir, 'summary.png')
                visualizer.create_funnel_summary(
                    engine=engine,
                    top_n_products=5,
                    output_path=summary_path
                )
                self.assertTrue(os.path.exists(summary_path))
            
            plt.close('all')
    
    def test_conversion_variance_detection(self):
        generator = UserBehaviorDataGenerator(num_products=30, num_users=2000, seed=888)
        
        with tempfile.TemporaryDirectory() as temp_dir:
            data_path = os.path.join(temp_dir, 'variance_test.csv')
            generator.save_to_csv(data_path)
            
            engine = AnalyticsEngine(weakness_threshold=0.15)
            engine.set_product_names(generator.get_product_names_dict())
            df = engine.load_data(data_path)
            metrics = engine.calculate_product_metrics(df)
            
            hot_products = [m for m in metrics.values() if '爆款' in m.product_name]
            problem_products = [m for m in metrics.values() if '问题' in m.product_name]
            
            hot_avg_add = np.mean([m.add_to_cart_rate for m in hot_products])
            problem_avg_add = np.mean([m.add_to_cart_rate for m in problem_products])
            
            print(f"\n数据分布验证:")
            print(f"  爆款商品数: {len(hot_products)}")
            print(f"  问题商品数: {len(problem_products)}")
            print(f"  爆款商品平均加购率: {hot_avg_add*100:.2f}%")
            print(f"  问题商品平均加购率: {problem_avg_add*100:.2f}%")
            
            self.assertGreater(hot_avg_add, problem_avg_add + 0.1, 
                "爆款商品加购率应该显著高于问题商品")
            
            weaknesses = engine.identify_weakness_products()
            
            problem_product_ids = set(range(21, 31))
            weakness_product_ids = set(w.product_id for w in weaknesses)
            
            problem_weakness_count = sum(1 for pid in problem_product_ids if pid in weakness_product_ids)
            
            print(f"  识别为短板的问题商品数: {problem_weakness_count}/10")
            print(f"  总识别短板环节数: {len(weaknesses)}")
            
            self.assertGreater(problem_weakness_count, 0, 
                "应该能识别出至少一些问题商品")
    
    def test_add_to_cart_rate_correctness(self):
        generator = UserBehaviorDataGenerator(num_products=30, num_users=1000, seed=777)
        df = generator.generate_data()
        
        engine = AnalyticsEngine()
        engine.set_product_names(generator.get_product_names_dict())
        metrics = engine.calculate_product_metrics(df)
        
        for product_id, m in metrics.items():
            expected_name = generator.get_product_name(product_id)
            self.assertEqual(m.product_name, expected_name)
            
            if m.total_visits > 0:
                expected_add_rate = m.add_to_cart_count / m.total_visits
                self.assertAlmostEqual(m.add_to_cart_rate, expected_add_rate, places=6)
        
        site_add_rate = engine.site_average['add_to_cart_rate']
        print(f"\n全站加购率: {site_add_rate*100:.2f}%")
        print(f"全站加购数: {engine.site_funnel_actual['cart']}")
        print(f"全站总访问数: {engine.site_funnel_actual['product_detail']}")
        
        expected_site_add_rate = (
            engine.site_funnel_actual['cart'] / 
            engine.site_funnel_actual['product_detail']
            if engine.site_funnel_actual['product_detail'] > 0 else 0
        )
        self.assertAlmostEqual(site_add_rate, expected_site_add_rate, places=6)


def run_tests():
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(TestDataGenerator))
    suite.addTests(loader.loadTestsFromTestCase(TestAnalyticsEngine))
    suite.addTests(loader.loadTestsFromTestCase(TestFunnelVisualizer))
    suite.addTests(loader.loadTestsFromTestCase(TestEndToEnd))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print("\n" + "="*60)
    print("测试结果汇总:")
    print(f"  运行测试数: {result.testsRun}")
    print(f"  成功: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"  失败: {len(result.failures)}")
    print(f"  错误: {len(result.errors)}")
    
    if result.failures:
        print("\n失败的测试:")
        for test, traceback in result.failures:
            print(f"  - {test}")
    
    if result.errors:
        print("\n错误的测试:")
        for test, traceback in result.errors:
            print(f"  - {test}")
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    exit(0 if success else 1)
