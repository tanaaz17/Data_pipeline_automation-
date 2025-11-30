"""
Analytics and Visualization Module
Creates automated reports and dashboards with Matplotlib and Seaborn
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
import numpy as np
import warnings
warnings.filterwarnings('ignore')

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 6)
plt.rcParams['font.size'] = 10

class SalesAnalytics:
    """Handles exploratory data analysis and visualization"""
    
    def __init__(self, db_manager):
        self.db = db_manager
        
    def generate_weekly_report(self, output_path='weekly_report.png'):
        """Generate comprehensive weekly sales report"""
        
        # Get data
        summary = self.db.get_sales_summary()
        top_products = self.db.get_product_performance(top_n=10)
        category_sales = self.db.get_sales_by_category()
        
        # Create figure with subplots
        fig = plt.figure(figsize=(16, 12))
        gs = fig.add_gridspec(3, 2, hspace=0.3, wspace=0.3)
        
        # 1. Revenue Trend
        ax1 = fig.add_subplot(gs[0, :])
        if not summary.empty:
            ax1.plot(summary['week_start'], summary['total_revenue'], 
                    marker='o', linewidth=2, color='#2E86AB')
            ax1.fill_between(summary['week_start'], summary['total_revenue'], 
                            alpha=0.3, color='#2E86AB')
            ax1.set_title('Weekly Revenue Trend', fontsize=14, fontweight='bold')
            ax1.set_xlabel('Week')
            ax1.set_ylabel('Revenue ($)')
            ax1.grid(True, alpha=0.3)
            
            # Add data labels
            for i, (x, y) in enumerate(zip(summary['week_start'], summary['total_revenue'])):
                if i % 2 == 0:  # Label every other point to avoid crowding
                    ax1.text(x, y, f'${y:,.0f}', ha='center', va='bottom', fontsize=8)
        
        # 2. Top Products by Revenue
        ax2 = fig.add_subplot(gs[1, 0])
        if not top_products.empty:
            colors = sns.color_palette("husl", len(top_products))
            bars = ax2.barh(top_products['product_name'], top_products['total_revenue'], color=colors)
            ax2.set_title('Top 10 Products by Revenue', fontsize=12, fontweight='bold')
            ax2.set_xlabel('Revenue ($)')
            
            # Add value labels
            for i, bar in enumerate(bars):
                width = bar.get_width()
                ax2.text(width, bar.get_y() + bar.get_height()/2, 
                        f'${width:,.0f}', ha='left', va='center', fontsize=8)
        
        # 3. Sales by Category
        ax3 = fig.add_subplot(gs[1, 1])
        if not category_sales.empty:
            colors = sns.color_palette("Set2", len(category_sales))
            wedges, texts, autotexts = ax3.pie(
                category_sales['revenue'], 
                labels=category_sales['category'],
                autopct='%1.1f%%',
                colors=colors,
                startangle=90
            )
            ax3.set_title('Revenue Distribution by Category', fontsize=12, fontweight='bold')
            
            # Improve text readability
            for autotext in autotexts:
                autotext.set_color('white')
                autotext.set_fontweight('bold')
        
        # 4. Order Count Trend
        ax4 = fig.add_subplot(gs[2, 0])
        if not summary.empty:
            ax4.bar(summary['week_start'], summary['total_orders'], 
                   color='#A23B72', alpha=0.7)
            ax4.set_title('Weekly Order Volume', fontsize=12, fontweight='bold')
            ax4.set_xlabel('Week')
            ax4.set_ylabel('Number of Orders')
            ax4.grid(True, alpha=0.3, axis='y')
        
        # 5. Average Order Value
        ax5 = fig.add_subplot(gs[2, 1])
        if not summary.empty:
            ax5.plot(summary['week_start'], summary['avg_order_value'], 
                    marker='s', linewidth=2, color='#F18F01', markersize=8)
            ax5.set_title('Average Order Value Trend', fontsize=12, fontweight='bold')
            ax5.set_xlabel('Week')
            ax5.set_ylabel('AOV ($)')
            ax5.grid(True, alpha=0.3)
            
            # Add trend line
            z = np.polyfit(range(len(summary)), summary['avg_order_value'], 1)
            p = np.poly1d(z)
            ax5.plot(summary['week_start'], p(range(len(summary))), 
                    "--", color='red', alpha=0.5, label='Trend')
            ax5.legend()
        
        # Add report metadata
        fig.suptitle(f'Weekly Sales Performance Report - Generated {datetime.now().strftime("%Y-%m-%d %H:%M")}',
                    fontsize=16, fontweight='bold', y=0.995)
        
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"Weekly report saved to {output_path}")
        return output_path
    
    def create_customer_analysis(self, output_path='customer_analysis.png'):
        """Analyze customer segments and behavior"""
        
        segments = self.db.get_customer_segments()
        
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        
        # Customer count by segment
        if not segments.empty:
            colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A']
            axes[0].bar(segments['customer_segment'], segments['customer_count'], 
                       color=colors, alpha=0.8)
            axes[0].set_title('Customer Distribution by Segment', fontsize=12, fontweight='bold')
            axes[0].set_xlabel('Segment')
            axes[0].set_ylabel('Number of Customers')
            axes[0].grid(True, alpha=0.3, axis='y')
            
            # Add value labels
            for i, (x, y) in enumerate(zip(segments['customer_segment'], segments['customer_count'])):
                axes[0].text(i, y, str(int(y)), ha='center', va='bottom', fontweight='bold')
            
            # Lifetime value by segment
            axes[1].barh(segments['customer_segment'], segments['avg_lifetime_value'], 
                        color=colors, alpha=0.8)
            axes[1].set_title('Average Lifetime Value by Segment', fontsize=12, fontweight='bold')
            axes[1].set_xlabel('Average Lifetime Value ($)')
            axes[1].grid(True, alpha=0.3, axis='x')
            
            # Add value labels
            for i, (y, x) in enumerate(zip(segments['customer_segment'], segments['avg_lifetime_value'])):
                axes[1].text(x, i, f'${x:,.0f}', ha='left', va='center', fontweight='bold')
        
        plt.suptitle('Customer Segmentation Analysis', fontsize=14, fontweight='bold')
        plt.tight_layout()
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"Customer analysis saved to {output_path}")
        return output_path
    
    def create_dashboard(self, output_path='dashboard.png'):
        """Create comprehensive dashboard"""
        
        # Fetch all necessary data
        summary = self.db.get_sales_summary()
        products = self.db.get_product_performance(top_n=5)
        categories = self.db.get_sales_by_category()
        
        # Create dashboard layout
        fig = plt.figure(figsize=(18, 10))
        gs = fig.add_gridspec(2, 3, hspace=0.3, wspace=0.3)
        
        # Key Metrics Cards (simulated)
        if not summary.empty:
            total_revenue = summary['total_revenue'].sum()
            total_orders = summary['total_orders'].sum()
            avg_order = summary['avg_order_value'].mean()
            
            metrics_text = f"""
            KEY METRICS
            
            Total Revenue: ${total_revenue:,.2f}
            Total Orders: {int(total_orders):,}
            Avg Order Value: ${avg_order:.2f}
            Active Period: {len(summary)} weeks
            """
            
            ax_metrics = fig.add_subplot(gs[0, 0])
            ax_metrics.text(0.1, 0.5, metrics_text, fontsize=12, 
                          verticalalignment='center', fontfamily='monospace',
                          bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.5))
            ax_metrics.axis('off')
        
        # Revenue trend
        ax1 = fig.add_subplot(gs[0, 1:])
        if not summary.empty:
            ax1.plot(summary['week_start'], summary['total_revenue'], 
                    marker='o', linewidth=2.5, color='#2E86AB', label='Revenue')
            ax1.fill_between(summary['week_start'], summary['total_revenue'], 
                            alpha=0.2, color='#2E86AB')
            ax1.set_title('Revenue Trend', fontsize=12, fontweight='bold')
            ax1.set_ylabel('Revenue ($)')
            ax1.grid(True, alpha=0.3)
            ax1.legend()
        
        # Top products
        ax2 = fig.add_subplot(gs[1, 0])
        if not products.empty:
            ax2.barh(products['product_name'], products['total_revenue'], 
                    color=sns.color_palette("viridis", len(products)))
            ax2.set_title('Top 5 Products', fontsize=12, fontweight='bold')
            ax2.set_xlabel('Revenue ($)')
        
        # Category distribution
        ax3 = fig.add_subplot(gs[1, 1])
        if not categories.empty:
            ax3.pie(categories['revenue'], labels=categories['category'], 
                   autopct='%1.1f%%', startangle=90,
                   colors=sns.color_palette("Set3", len(categories)))
            ax3.set_title('Category Mix', fontsize=12, fontweight='bold')
        
        # Units sold
        ax4 = fig.add_subplot(gs[1, 2])
        if not summary.empty:
            ax4.bar(summary['week_start'], summary['total_units'], 
                   color='#F18F01', alpha=0.7)
            ax4.set_title('Units Sold', fontsize=12, fontweight='bold')
            ax4.set_ylabel('Units')
            ax4.grid(True, alpha=0.3, axis='y')
        
        fig.suptitle('E-Commerce Sales Dashboard', fontsize=16, fontweight='bold')
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"Dashboard saved to {output_path}")
        return output_path
    
    def export_excel_report(self, output_path='sales_report.xlsx'):
        """Export data to Excel with multiple sheets"""
        
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            # Weekly summary
            summary = self.db.get_sales_summary()
            summary.to_excel(writer, sheet_name='Weekly Summary', index=False)
            
            # Top products
            products = self.db.get_product_performance(top_n=20)
            products.to_excel(writer, sheet_name='Top Products', index=False)
            
            # Category breakdown
            categories = self.db.get_sales_by_category()
            categories.to_excel(writer, sheet_name='Categories', index=False)
            
            # Customer segments
            segments = self.db.get_customer_segments()
            segments.to_excel(writer, sheet_name='Customer Segments', index=False)
        
        print(f"Excel report saved to {output_path}")
        return output_path


# Example usage
if __name__ == "__main__":
    from database_manager import DatabaseManager
    
    # Initialize
    db = DatabaseManager()
    analytics = SalesAnalytics(db)
    
    # Generate reports
    print("Generating analytics reports...")
    analytics.generate_weekly_report()
    analytics.create_customer_analysis()
    analytics.create_dashboard()
    analytics.export_excel_report()
    
    print("\nAll reports generated successfully!")
