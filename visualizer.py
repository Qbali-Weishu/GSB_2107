import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.font_manager as fm
import numpy as np
import os
import platform
from typing import Dict, Optional, List, Tuple
from analytics_engine import AnalyticsEngine, ProductMetrics

class FunnelVisualizer:
    STAGE_NAMES = {
        'product_detail': '商品详情页',
        'cart': '购物车',
        'checkout': '结算页',
        'payment_complete': '支付完成'
    }
    
    STAGE_ORDER = ['product_detail', 'cart', 'checkout', 'payment_complete']
    
    STAGE_PRIORITY = {
        '跳出率': 0,
        '加购率': 1,
        '结算发起率': 2,
        '支付完成率': 3
    }
    
    CHINESE_FONT_PRIORITY = [
        'Arial Unicode MS',
        'PingFang SC',
        'Hiragino Sans GB',
        'STHeiti',
        'Microsoft YaHei',
        'SimHei',
        'KaiTi',
        'SimSun',
        'Noto Sans CJK SC',
        'Source Han Sans CN',
        'WenQuanYi Micro Hei',
        'WenQuanYi Zen Hei'
    ]
    
    COLORS = {
        'site': '#2E8B57',
        'product': '#1E90FF',
        'site_light': '#98FB98',
        'product_light': '#87CEEB',
        '流失': '#FF6B6B',
        'text_dark': '#2C3E50',
        'text_light': '#7F8C8D'
    }
    
    def __init__(self, figsize: tuple = (12, 10), font_name: Optional[str] = None):
        self.figsize = figsize
        self.font_name = font_name
        self._setup_chinese_font()
    
    def _setup_chinese_font(self) -> None:
        if self.font_name:
            font_names = [self.font_name]
        else:
            font_names = self.CHINESE_FONT_PRIORITY
        
        system_fonts = {f.name for f in fm.fontManager.ttflist}
        
        selected_font = None
        for font_name in font_names:
            if font_name in system_fonts:
                selected_font = font_name
                break
        
        if selected_font:
            plt.rcParams['font.sans-serif'] = [selected_font] + plt.rcParams['font.sans-serif']
            self.current_font = selected_font
        else:
            print(f"警告: 未找到中文字体，图表中的中文可能显示为方框。")
            print(f"建议安装以下字体之一: {', '.join(self.CHINESE_FONT_PRIORITY[:5])}")
            self.current_font = plt.rcParams['font.sans-serif'][0]
        
        plt.rcParams['axes.unicode_minus'] = False
    
    @classmethod
    def list_available_chinese_fonts(cls) -> List[str]:
        system_fonts = {f.name for f in fm.fontManager.ttflist}
        available = []
        for font_name in cls.CHINESE_FONT_PRIORITY:
            if font_name in system_fonts:
                available.append(font_name)
        return available
    
    @classmethod
    def list_all_fonts(cls) -> List[str]:
        return sorted({f.name for f in fm.fontManager.ttflist})
    
    def _calculate_churn_data(self, funnel_data: Dict) -> List[Dict]:
        stages = self.STAGE_ORDER
        churn_data = []
        
        for i, stage in enumerate(stages):
            current_count = funnel_data[stage]
            
            if i == 0:
                churn_data.append({
                    'stage': stage,
                    'stage_name': self.STAGE_NAMES[stage],
                    'count': current_count,
                    'previous_count': current_count,
                    'churn_count': 0,
                    'churn_rate': 0.0,
                    'conversion_rate': 1.0
                })
            else:
                prev_count = funnel_data[stages[i-1]]
                churn_count = prev_count - current_count
                churn_rate = churn_count / prev_count if prev_count > 0 else 0
                conversion_rate = current_count / prev_count if prev_count > 0 else 0
                
                churn_data.append({
                    'stage': stage,
                    'stage_name': self.STAGE_NAMES[stage],
                    'count': current_count,
                    'previous_count': prev_count,
                    'churn_count': churn_count,
                    'churn_rate': churn_rate,
                    'conversion_rate': conversion_rate
                })
        
        return churn_data
    
    def _draw_trapezoid_funnel(
        self,
        ax,
        churn_data: List[Dict],
        title: str,
        color: str,
        max_width: Optional[float] = None,
        show_churn: bool = True,
        show_legend: bool = False
    ):
        n_stages = len(churn_data)
        
        if max_width is None:
            max_width = max([d['count'] for d in churn_data])
        
        ax.set_xlim(0, 1)
        ax.set_ylim(-0.7, n_stages - 0.3)
        ax.set_xticks([])
        ax.set_yticks([])
        
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['bottom'].set_visible(False)
        ax.spines['left'].set_visible(False)
        
        for i in range(n_stages):
            current_data = churn_data[i]
            y = n_stages - 1 - i
            
            current_width = current_data['count'] / max_width * 0.7
            current_left = (1 - current_width) / 2
            
            if i == 0:
                rect = mpatches.FancyBboxPatch(
                    (current_left, y - 0.35),
                    current_width,
                    0.7,
                    boxstyle="round,pad=0.03",
                    facecolor=color,
                    alpha=0.85,
                    edgecolor=color,
                    linewidth=2
                )
                ax.add_patch(rect)
            else:
                prev_data = churn_data[i-1]
                prev_width = prev_data['count'] / max_width * 0.7
                prev_left = (1 - prev_width) / 2
                
                trap_points = [
                    (prev_left, y + 0.35),
                    (prev_left + prev_width, y + 0.35),
                    (current_left + current_width, y - 0.35),
                    (current_left, y - 0.35)
                ]
                
                trap_x, trap_y = zip(*trap_points)
                ax.fill(trap_x, trap_y, color=color, alpha=0.85, edgecolor=color, linewidth=1)
                
                if show_churn and current_data['churn_count'] > 0:
                    churn_text = f"流失 {current_data['churn_count']}人\n({current_data['churn_rate']*100:.1f}%)"
                    
                    right_space = 1 - (prev_left + prev_width)
                    text_width_estimate = 0.25
                    
                    if right_space > text_width_estimate:
                        text_x = prev_left + prev_width + 0.02
                        text_y = y
                        ha = 'left'
                    else:
                        text_x = prev_left - 0.02
                        text_y = y
                        ha = 'right'
                    
                    ax.text(
                        text_x,
                        text_y,
                        churn_text,
                        va='center',
                        ha=ha,
                        fontsize=9,
                        color=self.COLORS['流失'],
                        fontweight='medium'
                    )
            
            text_x = current_left + current_width / 2
            text_y = y
            
            if i == 0:
                stage_text = f"{current_data['stage_name']}\n{current_data['count']}人 (100%)"
            else:
                stage_text = f"{current_data['stage_name']}\n{current_data['count']}人\n转化率: {current_data['conversion_rate']*100:.1f}%"
            
            ax.text(
                text_x,
                text_y,
                stage_text,
                ha='center',
                va='center',
                fontsize=10,
                fontweight='medium',
                color='white'
            )
        
        ax.set_title(title, fontsize=12, fontweight='bold', pad=15)
        
        if show_legend:
            self._add_funnel_legend(ax)
    
    def _add_funnel_legend(self, ax):
        site_patch = mpatches.Patch(color=self.COLORS['site'], label='全站平均')
        product_patch = mpatches.Patch(color=self.COLORS['product'], label='目标商品')
        churn_patch = mpatches.Patch(color=self.COLORS['流失'], label='流失人数/率')
        
        ax.legend(
            handles=[site_patch, product_patch, churn_patch],
            loc='lower center',
            bbox_to_anchor=(0.5, -0.08),
            ncol=3,
            fontsize=10,
            frameon=True,
            fancybox=True,
            shadow=True
        )
    
    def create_funnel_chart(
        self,
        funnel_data: Dict,
        title: str = "转化漏斗",
        color: str = None,
        output_path: Optional[str] = None,
        show_plot: bool = False,
        show_legend: bool = True
    ) -> plt.Figure:
        if color is None:
            color = self.COLORS['site']
        
        churn_data = self._calculate_churn_data(funnel_data)
        
        fig, ax = plt.subplots(1, 1, figsize=self.figsize)
        self._draw_trapezoid_funnel(ax, churn_data, title, color, show_legend=show_legend)
        
        plt.tight_layout()
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
            print(f"漏斗图已保存至: {output_path}")
        
        if show_plot:
            plt.show()
        
        return fig
    
    def create_comparison_funnel(
        self,
        site_funnel: Dict,
        product_funnel: Dict,
        product_name: str = "目标商品",
        output_path: Optional[str] = None,
        show_plot: bool = False
    ) -> plt.Figure:
        site_churn = self._calculate_churn_data(site_funnel)
        product_churn = self._calculate_churn_data(product_funnel)
        
        all_counts = [d['count'] for d in site_churn] + [d['count'] for d in product_churn]
        max_width = max(all_counts)
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 10), gridspec_kw={'width_ratios': [1, 1]})
        
        self._draw_trapezoid_funnel(
            ax1, 
            site_churn, 
            "全站平均漏斗", 
            self.COLORS['site'],
            max_width=max_width,
            show_churn=True,
            show_legend=False
        )
        
        self._draw_trapezoid_funnel(
            ax2, 
            product_churn, 
            f"{product_name} 漏斗", 
            self.COLORS['product'],
            max_width=max_width,
            show_churn=True,
            show_legend=False
        )
        
        plt.suptitle('漏斗对比分析：全站平均 vs 单品', fontsize=16, fontweight='bold', y=0.98)
        
        comparison_lines = []
        for i in range(len(self.STAGE_ORDER)):
            stage = self.STAGE_ORDER[i]
            site_count = site_funnel[stage]
            product_count = product_funnel[stage]
            
            if i == 0:
                site_rate = 100
                product_rate = 100
            else:
                prev_stage = self.STAGE_ORDER[i-1]
                site_rate = (site_count / site_funnel[prev_stage]) * 100 if site_funnel[prev_stage] > 0 else 0
                product_rate = (product_count / product_funnel[prev_stage]) * 100 if product_funnel[prev_stage] > 0 else 0
            
            stage_name = self.STAGE_NAMES[stage]
            rate_diff = product_rate - site_rate
            indicator = "↑" if rate_diff > 0 else "↓" if rate_diff < 0 else "="
            
            if i == 0:
                line = f"{stage_name}: 全站 {site_count}人 | 单品 {product_count}人"
            else:
                line = f"{stage_name}: 全站转化率 {site_rate:.1f}% | 单品 {product_rate:.1f}% | 差异 {indicator}{abs(rate_diff):.1f}%"
            comparison_lines.append(line)
        
        comparison_text = "关键指标对比:\n" + "\n".join(comparison_lines)
        
        fig.text(
            0.5,
            0.02,
            comparison_text,
            ha='center',
            va='bottom',
            fontsize=10,
            bbox=dict(boxstyle='round', facecolor='lightgray', alpha=0.3, pad=1)
        )
        
        self._add_funnel_legend(fig.add_axes([0.5, 0.001, 0.1, 0.01], frameon=False))
        
        plt.tight_layout(rect=[0, 0.08, 1, 0.95])
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
            print(f"漏斗对比图已保存至: {output_path}")
        
        if show_plot:
            plt.show()
        
        return fig
    
    def create_funnel_summary(
        self,
        engine: AnalyticsEngine,
        top_n_products: int = 6,
        output_path: Optional[str] = None,
        show_plot: bool = False
    ) -> plt.Figure:
        products = list(engine.product_metrics.values())
        sorted_products = sorted(products, key=lambda x: x.total_visits, reverse=True)[:top_n_products]
        
        site_funnel = engine.get_funnel_data()
        
        all_funnels = [site_funnel]
        for p in sorted_products:
            all_funnels.append(engine.get_funnel_data(p.product_id))
        
        all_counts = []
        for funnel in all_funnels:
            all_counts.extend(funnel.values())
        max_width = max(all_counts)
        
        n_plots = len(sorted_products) + 1
        
        if n_plots <= 3:
            n_cols = n_plots
            n_rows = 1
        elif n_plots <= 6:
            n_cols = 3
            n_rows = 2
        else:
            n_cols = 4
            n_rows = (n_plots + 3) // 4
        
        fig, axes = plt.subplots(n_rows, n_cols, figsize=(7 * n_cols, 10 * n_rows))
        
        if n_rows == 1:
            axes = [axes]
        elif n_cols == 1:
            axes = [[ax] for ax in axes]
        
        axes_flat = [ax for row in axes for ax in row]
        
        site_churn = self._calculate_churn_data(site_funnel)
        self._draw_trapezoid_funnel(
            axes_flat[0],
            site_churn,
            "全站平均",
            self.COLORS['site'],
            max_width=max_width,
            show_churn=True,
            show_legend=False
        )
        
        colors = ['#1E90FF', '#FF8C00', '#9932CC', '#00CED1', '#E91E63', '#32CD32', '#FF69B4', '#20B2AA']
        for i, (product, ax) in enumerate(zip(sorted_products, axes_flat[1:])):
            product_funnel = engine.get_funnel_data(product.product_id)
            product_churn = self._calculate_churn_data(product_funnel)
            color = colors[i % len(colors)]
            
            self._draw_trapezoid_funnel(
                ax,
                product_churn,
                f"商品{product.product_id}\n({product.product_name})\n{product.total_visits}次访问",
                color,
                max_width=max_width,
                show_churn=True,
                show_legend=False
            )
        
        for ax in axes_flat[n_plots:]:
            ax.set_visible(False)
        
        plt.suptitle(f'漏斗分析概览（Top {len(sorted_products)} 访问量商品）', fontsize=18, fontweight='bold', y=0.98)
        
        self._add_funnel_legend(fig.add_axes([0.5, 0.005, 0.1, 0.01], frameon=False))
        
        plt.tight_layout(rect=[0, 0.03, 1, 0.95])
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
            print(f"汇总漏斗图已保存至: {output_path}")
        
        if show_plot:
            plt.show()
        
        return fig
    
    def create_horizontal_funnel_comparison(
        self,
        site_funnel: Dict,
        product_funnel: Dict,
        product_name: str = "目标商品",
        output_path: Optional[str] = None,
        show_plot: bool = False
    ):
        return self.create_comparison_funnel(
            site_funnel=site_funnel,
            product_funnel=product_funnel,
            product_name=product_name,
            output_path=output_path,
            show_plot=show_plot
        )


if __name__ == "__main__":
    print("可用中文字体:", FunnelVisualizer.list_available_chinese_fonts())
    
    from data_generator import UserBehaviorDataGenerator
    from analytics_engine import AnalyticsEngine
    
    generator = UserBehaviorDataGenerator(num_products=30, num_users=500)
    generator.save_to_csv('user_behavior_logs.csv')
    
    engine = AnalyticsEngine()
    engine.set_product_names(generator.get_product_names_dict())
    df = engine.load_data('user_behavior_logs.csv')
    metrics = engine.calculate_product_metrics(df)
    weaknesses = engine.identify_weakness_products()
    
    visualizer = FunnelVisualizer()
    print(f"当前使用字体: {visualizer.current_font}")
    
    site_funnel = engine.get_funnel_data()
    
    visualizer.create_funnel_chart(
        funnel_data=site_funnel,
        title="全站平均转化漏斗",
        color=visualizer.COLORS['site'],
        output_path='site_funnel.png'
    )
    
    if weaknesses:
        weakest = weaknesses[0]
        product_funnel = engine.get_funnel_data(weakest.product_id)
        
        visualizer.create_comparison_funnel(
            site_funnel=site_funnel,
            product_funnel=product_funnel,
            product_name=weakest.product_name,
            output_path='funnel_comparison.png'
        )
    
    visualizer.create_funnel_summary(
        engine=engine,
        top_n_products=5,
        output_path='funnel_summary.png'
    )
