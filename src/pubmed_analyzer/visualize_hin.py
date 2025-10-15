from pyvis.network import Network
import networkx as nx
import pandas as pd
import os

from build_hin import build_hin_from_csv 

def visualize_hin(g, output_filename="hin_visualization.html"):
    
    if not isinstance(g, nx.Graph) or g.number_of_nodes() == 0:
        print("Đồ thị không hợp lệ hoặc rỗng. Không thể trực quan hóa.")
        return

    print(f"Bắt đầu quá trình trực quan hóa cho đồ thị với {g.number_of_nodes()} nút và {g.number_of_edges()} cạnh.")

    # --- 1. Tạo đối tượng Network của Pyvis ---
    # Cấu hình cho đồ thị lớn, với nền tối và chữ trắng.
    net = Network(height="800px", width="100%", bgcolor="#222222", font_color="white", notebook=False, directed=nx.is_directed(g))

    # --- 2. Định nghĩa bảng màu cho các loại nút ---
    color_map = {
        'Paper': '#FF6347',   # Màu đỏ cà chua
        'Author': '#4682B4',  # Màu xanh thép
        'Journal': '#32CD32', # Màu xanh lá chanh
        'Keyword': '#FFD700'  # Màu vàng gold
    }

    # --- 3. Thêm các nút vào mạng Pyvis với tùy chỉnh kiểu dáng ---
    for node_id, attrs in g.nodes(data=True):
        node_type = attrs.get('type', 'Unknown')
        node_color = color_map.get(node_type, '#808080') # Mặc định là màu xám nếu không rõ loại

        # Đảm bảo ID của nút luôn là một chuỗi ký tự để tương thích với Pyvis
        node_id_str = str(node_id)
        
        # Tạo một tiêu đề đa dạng (rich title) để hiển thị khi di chuột qua
        # Tiêu đề là một chuỗi HTML chứa các thuộc tính của nút
        title_html = f"<b>ID:</b> {node_id_str}<br>"
        for key, value in attrs.items():
            # Cắt bớt các giá trị dài để hiển thị gọn hơn
            display_value = str(value)
            if len(display_value) > 100:
                display_value = display_value[:100] + '...'
            title_html += f"<b>{key.capitalize()}:</b> {display_value}<br>"

        # Thêm nút vào mạng Pyvis
        net.add_node(node_id_str, 
                     label=node_id_str, 
                     title=title_html, 
                     color=node_color, 
                     size=15 if node_type == 'Paper' else 10) # Làm cho các nút bài báo lớn hơn một chút

    # --- 4. Thêm các cạnh vào mạng Pyvis ---
    # Phải lặp qua các cạnh và ép kiểu ID thành chuỗi để đảm bảo khớp với các nút đã thêm
    print("Thêm các cạnh vào đồ thị trực quan...")
    edges_as_str = [(str(u), str(v)) for u, v in g.edges()]
    net.add_edges(edges_as_str)

    # --- 5. Cấu hình các tùy chọn vật lý và tương tác ---
    # Điều này giúp quá trình sắp xếp bố cục đồ thị nhanh và ổn định hơn
    net.show_buttons(filter_=['physics'])
    
    # --- 6. Tạo và lưu file HTML ---
    try:
        net.save_graph(output_filename)
        print(f"\n🎉 Đã tạo file trực quan hóa tương tác thành công!")
        # Cung cấp đường dẫn tuyệt đối để người dùng dễ dàng mở file
        print(f"Vui lòng mở file sau trong trình duyệt web của bạn: '{os.path.abspath(output_filename)}'")
    except Exception as e:
        print(f"Đã xảy ra lỗi khi lưu đồ thị: {e}")


if __name__ == '__main__':
    # Định nghĩa thư mục chứa các file CSV đã được chuẩn hóa
    HIN_DATA_DIR = 'hin_data'
    
    # Bước 1: Xây dựng đồ thị HIN từ các file CSV
    print("--- Bước 1: Xây dựng đồ thị HIN ---")
    hin_graph = build_hin_from_csv(HIN_DATA_DIR)
    
    # Bước 2: Nếu đồ thị được xây dựng thành công, hãy trực quan hóa nó
    if hin_graph:
        print("\n--- Bước 2: Trực quan hóa đồ thị ---")
        # Đối với các đồ thị lớn, việc trực quan hóa toàn bộ có thể chậm hoặc làm treo trình duyệt.
        # Vì vậy, chúng ta sẽ tạo một đồ thị con nhỏ hơn, dễ quản lý hơn để có trải nghiệm tốt nhất.
        # Chúng ta sẽ lấy một mẫu gồm 200 nút nếu đồ thị quá lớn.
        if hin_graph.number_of_nodes() > 200:
            print("Đồ thị quá lớn. Đang tạo một đồ thị con ngẫu nhiên để trực quan hóa...")
            
            # Lấy danh sách tất cả các nút
            all_nodes = list(hin_graph.nodes())
            
            # Chọn một mẫu ngẫu nhiên gồm 200 nút
            import random
            sample_nodes = random.sample(all_nodes, 200)
            
            # Tạo một đồ thị con chỉ chứa các nút này và các cạnh giữa chúng
            subgraph = hin_graph.subgraph(sample_nodes)
            
            print(f"Đồ thị con đã được tạo với {subgraph.number_of_nodes()} nút và {subgraph.number_of_edges()} cạnh.")
            visualize_hin(subgraph, output_filename="hin_subgraph_visualization.html")
        else:
            visualize_hin(hin_graph, output_filename="hin_visualization.html")
    else:
        print("\nKhông thể xây dựng đồ thị HIN, bỏ qua bước trực quan hóa.")
