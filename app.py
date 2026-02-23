import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import matplotlib.pyplot as plt
import seaborn as sns

# =============================================================================
# 1. CẤU HÌNH TRANG & CSS
# =============================================================================
st.set_page_config(
    page_title="Olist E-Commerce Dashboard",
    page_icon="🛒",
    layout="wide"
)

# Custom CSS để giao diện đẹp hơn
st.markdown("""
<style>
    .metric-card {
        background-color: #f0f2f6;
        border-radius: 10px;
        padding: 20px;
        text-align: center;
        box-shadow: 2px 2px 5px rgba(0,0,0,0.1);
    }
    .stPlotlyChart {
        background-color: #ffffff;
        border-radius: 10px;
        padding: 10px;
        box-shadow: 1px 1px 3px rgba(0,0,0,0.1);
    }
</style>
""", unsafe_allow_html=True)

# =============================================================================
# 2. XỬ LÝ DỮ LIỆU (CACHING)
# =============================================================================
@st.cache_data
def load_and_process_data():
    """
    Load dữ liệu từ các file CSV và thực hiện các bước tiền xử lý cơ bản
    như trong notebook: convert datetime, merge bảng.
    """
    try:
        # Load datasets
        orders = pd.read_csv('olist_orders_dataset.csv')
        items = pd.read_csv('olist_order_items_dataset.csv')
        customers = pd.read_csv('olist_customers_dataset.csv')
        reviews = pd.read_csv('olist_order_reviews_dataset.csv', encoding='ISO-8859-1')
        products = pd.read_csv('olist_products_dataset.csv')
        
        # 1. Xử lý thời gian (Datetime Conversion)
        time_cols = ['order_purchase_timestamp', 'order_approved_at', 
                     'order_delivered_carrier_date', 'order_delivered_customer_date', 
                     'order_estimated_delivery_date']
        for col in time_cols:
            orders[col] = pd.to_datetime(orders[col])
            
        reviews['review_creation_date'] = pd.to_datetime(reviews['review_creation_date'])

        # 2. Merge dữ liệu (Tạo bảng master_df)
        # Orders + Items
        merged_df = orders.merge(items, on='order_id', how='left')
        # + Customers
        merged_df = merged_df.merge(customers, on='customer_id', how='left')
        # + Products (để lấy category)
        merged_df = merged_df.merge(products, on='product_id', how='left')
        
        # 3. Tính toán thêm các cột phái sinh
        # Tổng giá trị đơn hàng (Price + Freight)
        merged_df['total_value'] = merged_df['price'] + merged_df['freight_value']
        
        # Thời gian giao hàng thực tế (ngày)
        orders['delivery_days'] = (orders['order_delivered_customer_date'] - orders['order_purchase_timestamp']).dt.days
        
        return orders, merged_df, reviews
        
    except FileNotFoundError as e:
        st.error(f"Lỗi: Không tìm thấy file dữ liệu. Chi tiết: {e}")
        return None, None, None

# Load data
orders, master_df, reviews = load_and_process_data()

if master_df is not None:
    # =============================================================================
    # 3. SIDEBAR - BỘ LỌC
    # =============================================================================
    st.sidebar.title("🔍 Bộ Lọc Dữ Liệu")
    
    # Filter theo thời gian
    min_date = master_df['order_purchase_timestamp'].min().date()
    max_date = master_df['order_purchase_timestamp'].max().date()
    
    start_date, end_date = st.sidebar.date_input(
        "Chọn khoảng thời gian:",
        [min_date, max_date],
        min_value=min_date,
        max_value=max_date
    )
    
    # Filter theo bang (State)
    all_states = sorted(master_df['customer_state'].dropna().unique())
    
    # Thêm checkbox "Chọn tất cả"
    select_all_states = st.sidebar.checkbox("Chọn tất cả các Bang", value=False)

    if select_all_states:
        # Nếu chọn "Tất cả", danh sách selected_states sẽ lấy toàn bộ all_states
        selected_states = all_states
        # Hiển thị một thông báo nhỏ hoặc vô hiệu hóa multiselect để người dùng biết
        st.sidebar.info(f"Đang chọn tất cả {len(all_states)} bang.")
    else:
        # Nếu không tick chọn tất cả, hiện multiselect như bình thường
        selected_states = st.sidebar.multiselect(
            "Chọn Bang cụ thể:", 
            options=all_states, 
            default=all_states[:5]
        )

    # Áp dụng filter
    filtered_df = master_df[
        (master_df['order_purchase_timestamp'].dt.date >= start_date) &
        (master_df['order_purchase_timestamp'].dt.date <= end_date) &
        (master_df['customer_state'].isin(selected_states))
    ]
    
    filtered_orders = orders[
        (orders['order_purchase_timestamp'].dt.date >= start_date) &
        (orders['order_purchase_timestamp'].dt.date <= end_date)
    ]

    # =============================================================================
    # 4. GIAO DIỆN CHÍNH (TABS)
    # =============================================================================
    st.title("PHÂN TÍCH SƠ LƯỢC VỀ BỘ DỮ LIỆU BÁN LẺ CỦA OLIST")
    st.markdown("Dashboard phân tích hiệu quả kinh doanh, vận hành và khách hàng.")
    st.markdown("Phân tích chi tiết vui lòng xem tại [Kaggle](https://www.kaggle.com/code/caothnhnguyn/olist-e-commerce-analysis)")

    tab1, tab2, tab3, tab4 = st.tabs([
        "📈 Tổng Quan Kinh Doanh", 
        "🚚 Hiệu Suất Giao Vận", 
        "👥 Phân Tích Khách Hàng",
        "⭐ Đánh Giá & Reviews"
    ])

    # --- TAB 1: TỔNG QUAN KINH DOANH ---
    with tab1:
        st.subheader("Tổng Quan Hiệu Suất (Key Metrics)")
        
        # Tính toán KPIs
        total_revenue = filtered_df['price'].sum()
        total_orders = filtered_orders['order_id'].nunique()
        avg_ticket = total_revenue / total_orders if total_orders > 0 else 0
        
        col1, col2, col3 = st.columns(3)
        col1.metric("💰 Tổng Doanh Thu", f"{total_revenue:,.0f} BRL")
        col2.metric("📦 Tổng Đơn Hàng", f"{total_orders:,.0f}")
        col3.metric("🏷️ Giá Trị TB/Đơn (AOV)", f"{avg_ticket:,.2f} BRL")
        
        st.divider()
        
        # Biểu đồ xu hướng doanh thu (Line Chart)
        st.subheader("Xu Hướng Doanh Thu Theo Thời Gian")
        
        # Group by tháng
        revenue_over_time = filtered_df.groupby(
            filtered_df['order_purchase_timestamp'].dt.to_period("M")
        )['price'].sum().reset_index()
        revenue_over_time['order_purchase_timestamp'] = revenue_over_time['order_purchase_timestamp'].astype(str)
        
        fig_rev = px.line(
            revenue_over_time, 
            x='order_purchase_timestamp', 
            y='price',
            markers=True,
            title='Doanh Thu Theo Tháng',
            labels={'order_purchase_timestamp': 'Tháng', 'price': 'Doanh Thu (BRL)'}
        )
        fig_rev.update_traces(line_color='#2980b9', line_width=3)
        st.plotly_chart(fig_rev, use_container_width=True)
        
        # Biểu đồ Top Categories (Bar Chart)
        st.subheader("Top Danh Mục Sản Phẩm Bán Chạy")
        top_cats = filtered_df['product_category_name'].value_counts().head(10).reset_index()
        top_cats.columns = ['Category', 'Count']
        
        fig_cat = px.bar(
            top_cats, 
            x='Count', 
            y='Category', 
            orientation='h',
            title='Top 10 Danh Mục Theo Số Lượng Bán',
            color='Count',
            color_continuous_scale='Blues'
        )
        fig_cat.update_layout(yaxis={'categoryorder':'total ascending'})
        st.plotly_chart(fig_cat, use_container_width=True)

    # --- TAB 2: HIỆU SUẤT GIAO VẬN ---
    with tab2:
        st.subheader("Phân Tích Thời Gian Giao Hàng")
        
        # Histogram thời gian giao hàng
        valid_delivery = filtered_orders.dropna(subset=['delivery_days'])
        avg_delivery = valid_delivery['delivery_days'].mean()
        
        col_d1, col_d2 = st.columns([1, 3])
        with col_d1:
            st.metric("Thời gian giao trung bình", f"{avg_delivery:.1f} ngày")
            st.info("Biểu đồ bên phải thể hiện phân phối số ngày khách hàng phải chờ để nhận được hàng.")
            
        with col_d2:
            fig_hist = px.histogram(
                valid_delivery, 
                x='delivery_days', 
                nbins=50,
                title='Phân Phối Thời Gian Giao Hàng (Ngày)',
                color_discrete_sequence=['#2ecc71']
            )
            fig_hist.add_vline(x=avg_delivery, line_dash="dash", line_color="red", annotation_text="Trung bình")
            st.plotly_chart(fig_hist, use_container_width=True)
            
        # So sánh Estimated vs Actual
        st.subheader("Độ Chính Xác Của Dự Kiến Giao Hàng")
        
        # Tính toán dữ liệu (Giữ nguyên logic cũ của bạn)
        valid_delivery['delay'] = (valid_delivery['order_delivered_customer_date'] - valid_delivery['order_estimated_delivery_date']).dt.days
        valid_delivery['status'] = valid_delivery['delay'].apply(lambda x: 'Sớm/Đúng hạn' if x <= 0 else 'Trễ hạn')
        
        status_counts = valid_delivery['status'].value_counts().reset_index()
        status_counts.columns = ['Status', 'Count']
        
        # Tạo biểu đồ Donut (hiện đại hơn Pie)
        fig_pie = px.pie(
            status_counts, 
            values='Count', 
            names='Status', 
            hole=0.5, # Tạo lỗ ở giữa để thành biểu đồ Donut
            color='Status',
            color_discrete_map={'Sớm/Đúng hạn':'#2ecc71', 'Trễ hạn':'#e74c3c'}
        )

        # Cấu hình Layout để không bị che khuất
        fig_pie.update_layout(
            margin=dict(l=20, r=20, t=30, b=20), # Thu hẹp lề tối đa
            height=350, # Khống chế chiều cao vừa phải
            legend=dict(
                orientation="h",       # Chuyển chú thích sang nằm ngang
                yanchor="bottom",
                y=-0.1,                # Đẩy chú thích xuống dưới biểu đồ
                xanchor="center",
                x=0.5
            )
        )

        # Hiển thị phần trăm ngay trên biểu đồ
        fig_pie.update_traces(textinfo='percent+label', pull=[0.1, 0]) 

        # Đưa vào cột giữa để thu nhỏ kích thước tổng thể nếu cần
        col_c1, col_c2, col_c3 = st.columns([1, 2, 1])
        with col_c2:
            st.plotly_chart(fig_pie, use_container_width=True)

    # --- TAB 3: PHÂN TÍCH KHÁCH HÀNG (RFM) ---
    with tab3:
        st.subheader("Phân Khúc Khách Hàng (RFM Analysis)")
        st.markdown("**Recency**: Số ngày từ lần mua cuối, **Frequency**: Tần suất mua, **Monetary**: Tổng chi tiêu")
        
        # Tính toán RFM đơn giản
        snapshot_date = filtered_df['order_purchase_timestamp'].max()
        
        rfm = filtered_df.groupby('customer_unique_id').agg({
            'order_purchase_timestamp': lambda x: (snapshot_date - x.max()).days,
            'order_id': 'nunique',
            'total_value': 'sum'
        }).reset_index()
        
        rfm.columns = ['customer_id', 'Recency', 'Frequency', 'Monetary']
        
        # Hiển thị mẫu dữ liệu RFM
        with st.expander("Xem dữ liệu RFM chi tiết"):
            st.dataframe(rfm.head(100))
            
        # Scatter plot R vs M
        fig_rfm = px.scatter(
            rfm, 
            x='Recency', 
            y='Monetary', 
            size='Frequency',
            title='Mối Quan Hệ Giữa Recency, Frequency và Monetary',
            opacity=0.6,
            labels={'Recency': 'Số ngày từ lần mua cuối', 'Monetary': 'Tổng chi tiêu (BRL)'},
            color_discrete_sequence=['#9b59b6']
        )
        st.plotly_chart(fig_rfm, use_container_width=True)

    # --- TAB 4: ĐÁNH GIÁ & REVIEWS ---
    with tab4:
        st.subheader("Phân Tích Đánh Giá Của Khách Hàng")
        
        # Phân phối điểm số
        review_counts = reviews['review_score'].value_counts().sort_index().reset_index()
        review_counts.columns = ['Score', 'Count']
        
        col_r1, col_r2 = st.columns([2, 1])
        
        with col_r1:
            fig_score = px.bar(
                review_counts, 
                x='Score', 
                y='Count', 
                title='Phân Phối Điểm Đánh Giá (1-5 Sao)',
                color='Count',
                color_continuous_scale='RdYlGn'
            )
            st.plotly_chart(fig_score, use_container_width=True)
            
        with col_r2:
            avg_score = reviews['review_score'].mean()
            st.metric("Điểm Đánh Giá Trung Bình", f"{avg_score:.2f} / 5.0")
            st.write("Đa số khách hàng đánh giá 5 sao, cho thấy sự hài lòng chung là tích cực.")
            st.write("Đa số khách hàng đánh giá 5 sao, cho thấy sự hài lòng chung là tích cực.")

else:
    st.warning("Vui lòng tải file dữ liệu lên thư mục ứng dụng để bắt đầu.")

# Footer
st.markdown("---")