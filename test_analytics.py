import unittest
import pandas as pd
import numpy as np
import os
import tempfile
from datetime import datetime, timedelta
from data_generator import UserBehaviorDataGenerator
from analytics_engine import AnalyticsEngine, ProductMetrics, WeaknessProduct
from visualizer import FunnelVisualizer


class TestDataGenerator(unittest.TestCase):
    def setUp(self):
        self.generator = UserBehaviorDataGenerator(num_products=30, num_users=500)
    
    def test_product_creation_with_variance(self):
        products = self.generator.products
        self.assertEqual(len(products), 30)
        
        for i in range(5):
            self.assertEqual(products[i]['bounce_rate'], 0.15)
            self.assertEqual(products[i]['add_to_cart_rate'], 0.70)
        
        for i in range(5, 10):
            self.assertEqual(products[i]['bounce_rate'], 0.25)
            self.assertEqual(products[i]['add_to_cart_rate'], 0.55)
        
        for i in range(10, 20):
            self.assertEqual(products[i]['bounce_rate'], 0.40)
            self.assertEqual(products[i]['add_to_cart_rate'], 0.40)
        
        for i in range(20, 30):
            self.assertEqual(products[i]['bounce_rate'], 0.65)
            self.assertEqual(products[i]['add_to_cart_rate'], 0.20)
    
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
        metrics = self.engine.calculate_product_metrics(self.test_df)
        
        product1 = metrics[1]
        after_detail = product1.total_visits - product1.bounce_count
        self.assertEqual(after_detail, 2)
        self.assertEqual(product1.add_to_cart_count, 2)
        self.assertAlmostEqual(product1.add_to_cart_rate, 1.0, places=4)
        
        product2 = metrics[2]
        after_detail = product2.total_visits - product2.bounce_count
        self.assertEqual(after_detail, 1)
        self.assertEqual(product2.add_to_cart_count, 1)
        self.assertAlmostEqual(product2.add_to_cart_rate, 1.0, places=4)
    
    def test_calculate_checkout_rate(self):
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
        metrics = self.engine.calculate_product_metrics(self.test_df)
        
        product1 = metrics[1]
        self.assertEqual(product1.checkout_count, 1)
        self.assertEqual(product1.payment_count, 1)
        self.assertAlmostEqual(product1.payment_rate, 1.0, places=4)
        
        product2 = metrics[2]
        self.assertEqual(product2.checkout_count, 1)
        self.assertEqual(product2.payment_count, 0)
        self.assertAlmostEqual(product2.payment_rate, 0.0, places=4)
    
    def test_site_average_calculation(self):
        metrics = self.engine.calculate_product_metrics(self.test_df)
        
        self.assertIsNotNone(self.engine.site_average)
        self.assertEqual(self.engine.site_average['total_visits'], 5)
        
        expected_bounce = 2/5
        self.assertAlmostEqual(self.engine.site_average['bounce_rate'], expected_bounce, places=4)
    
    def test_get_funnel_data(self):
        self.engine.calculate_product_metrics(self.test_df)
        
        site_funnel = self.engine.get_funnel_data()
        self.assertEqual(site_funnel['product_detail'], 5)
        
        product_funnel = self.engine.get_funnel_data(1)
        self.assertEqual(product_funnel['product_detail'], 3)
        self.assertEqual(product_funnel['cart'], 2)
        self.assertEqual(product_funnel['checkout'], 1)
        self.assertEqual(product_funnel['payment_complete'], 1)
        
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
            import matplotlib.pyplot as plt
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
        generator = UserBehaviorDataGenerator(num_products=30, num_users=500)
        
        with tempfile.TemporaryDirectory() as temp_dir:
            data_path = os.path.join(temp_dir, 'test_logs.csv')
            generator.save_to_csv(data_path)
            
            engine = AnalyticsEngine(weakness_threshold=0.2)
            df = engine.load_data(data_path)
            
            metrics = engine.calculate_product_metrics(df)
            self.assertGreater(len(metrics), 0)
            
            weaknesses = engine.identify_weakness_products()
            self.assertIsInstance(weaknesses, list)
            
            engine.export_results(os.path.join(temp_dir, 'analysis'))
            self.assertTrue(os.path.exists(os.path.join(temp_dir, 'analysis_product_metrics.csv')))
            
            visualizer = FunnelVisualizer()
            site_funnel = engine.get_funnel_data()
            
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
            
            import matplotlib.pyplot as plt
            plt.close('all')
    
    def test_conversion_variance_detection(self):
        generator = UserBehaviorDataGenerator(num_products=30, num_users=200)
        
        with tempfile.TemporaryDirectory() as temp_dir:
            data_path = os.path.join(temp_dir, 'variance_test.csv')
            generator.save_to_csv(data_path)
            
            engine = AnalyticsEngine(weakness_threshold=0.15)
            df = engine.load_data(data_path)
            metrics = engine.calculate_product_metrics(df)
            
            weaknesses = engine.identify_weakness_products()
            
            problem_product_ids = list(range(21, 31))
            weakness_product_ids = set(w.product_id for w in weaknesses)
            
            problem_weakness_count = sum(1 for pid in problem_product_ids if pid in weakness_product_ids)
            
            print(f"\n问题商品数: 10")
            print(f"识别为短板的问题商品数: {problem_weakness_count}")
            print(f"总识别短板环节数: {len(weaknesses)}")
            
            self.assertGreater(problem_weakness_count, 0)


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
