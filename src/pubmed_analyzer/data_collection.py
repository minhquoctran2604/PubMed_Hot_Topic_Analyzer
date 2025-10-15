import pandas as pd
import time
import json
import unicodedata
from datetime import datetime
import requests
from bs4 import BeautifulSoup
from Bio import Entrez
from unidecode import unidecode
import socket
from urllib.error import URLError

# --- Cấu hình ---
Entrez.email = "mqt2604@gmail.com"
Entrez.api_key = 'b03f24217cfc31a374883fc125f300faca08'  

# thời gian tối đa chờ phản hồi từ máy chủ NCBI  
socket.setdefaulttimeout(30)

def fetch_pubmed_articles_by_date(start_date, end_date, max_docs=500, batch_size=50):
    """
    Tải và xử lý các bài báo từ PubMed trong một khoảng thời gian nhất định,
    bao gồm cả từ khóa MeSH, tên tạp chí và dữ liệu trích dẫn.
    """
    # Tìm nạp thêm ID để dự phòng cho các lỗi tải về sau.
    buffer_factor = 1.2
    fetch_limit = int(max_docs * buffer_factor)
    
    search_term = f'(("{start_date}"[PDAT] : "{end_date}"[PDAT])) AND ("Journal Article"[PT] OR "Review"[PT])'
    print(f"🔄 Đang tìm nạp tối đa {fetch_limit} ID bài báo từ PubMed để có được {max_docs} bài báo thành công...")
    
    try:
        print(f"🔍 Thực hiện truy vấn: {search_term}")
        handle = Entrez.esearch(db="pubmed", term=search_term, retmax=fetch_limit)
        record = Entrez.read(handle)
        handle.close()
        pubmed_ids = record.get("IdList", [])
        
        if not pubmed_ids:
            print("❌ Không tìm thấy kết quả nào cho khoảng ngày đã cho.")
            return []
            
        print(f"✅ Tìm thấy {len(pubmed_ids)} bài báo tiềm năng. Bắt đầu xử lý cho đến khi thu thập đủ {max_docs} bài...")

    except (URLError, socket.timeout) as net_err:
        print(f"❌ Lỗi mạng hoặc timeout khi tìm kiếm ID: {net_err}")
        return []
    except Exception as e:
        print(f"❌ Lỗi API Entrez khi tìm kiếm: {e}")
        return []

    def clean_text(text):
        if not text:
            return ""
        # Chuẩn hóa và loại bỏ các ký tự không cần thiết
        text = "".join(char for char in text if unicodedata.category(char) != "Zs" or char == " ")
        return " ".join(text.split())

    def get_authors(soup):
        authors = []
        author_list = soup.find("AuthorList")
        if author_list:
            for author in author_list.find_all("Author"):
                last_name = author.find("LastName")
                fore_name = author.find("ForeName")
                if last_name and fore_name:
                    authors.append(f"{fore_name.get_text()} {last_name.get_text()}")
        return authors

    def get_publication_date(soup):
        pub_date = soup.find("PubDate")
        if pub_date:
            year = pub_date.find("Year")
            month = pub_date.find("Month")
            day = pub_date.find("Day")
            date_parts = []
            if year: date_parts.append(year.get_text())
            if month: date_parts.append(month.get_text().zfill(2))
            if day: date_parts.append(day.get_text().zfill(2))
            return "-".join(date_parts)
        return ""

    def get_full_text(soup):
        abstract = soup.find("Abstract")
        if abstract:
            # Nối các phần của abstract lại với nhau
            abstract_texts = abstract.find_all("AbstractText")
            return " ".join(clean_text(part.get_text(separator=" ", strip=True)) for part in abstract_texts)
        return ""

    def get_journal_title(soup):
        journal = soup.find("Journal")
        if journal:
            title = journal.find("Title")
            if title:
                return clean_text(title.get_text())
        return ""

    def get_mesh_terms(soup):
        mesh_headings = []
        mesh_list = soup.find("MeshHeadingList")
        if mesh_list:
            for mesh_heading in mesh_list.find_all("MeshHeading"):
                descriptor_name = mesh_heading.find("DescriptorName")
                if descriptor_name:
                    mesh_headings.append(descriptor_name.get_text())
        return mesh_headings

    def get_citation_data(pubmed_id):
        """Lấy danh sách ID bài báo trích dẫn và được trích dẫn."""
        citations = {'cited_by': [], 'references': []}
        print(f"    🔗 Đang lấy dữ liệu trích dẫn cho ID {pubmed_id}...")
        try:
            # Lấy các bài báo trích dẫn bài này (cited_by)
            handle_citedin = Entrez.elink(dbfrom="pubmed", id=pubmed_id, linkname="pubmed_pubmed_citedin")
            results_citedin = Entrez.read(handle_citedin)
            handle_citedin.close()
            if results_citedin and results_citedin[0].get("LinkSetDb"):
                citations['cited_by'] = [link["Id"] for link in results_citedin[0]["LinkSetDb"][0]["Link"]]

            time.sleep(0.35) # Nghỉ giữa các lệnh gọi

            # Lấy các bài báo mà bài này trích dẫn (references)
            handle_refs = Entrez.elink(dbfrom="pubmed", id=pubmed_id, linkname="pubmed_pubmed_refs")
            results_refs = Entrez.read(handle_refs)
            handle_refs.close()
            if results_refs and results_refs[0].get("LinkSetDb"):
                citations['references'] = [link["Id"] for link in results_refs[0]["LinkSetDb"][0]["Link"]]
            
            print(f"    ✅ Trích dẫn: {len(citations['cited_by'])} cited_by, {len(citations['references'])} references")
                
        except Exception as e:
            print(f"    ⚠️ Không thể lấy dữ liệu trích dẫn cho ID {pubmed_id}: {e}")
        return citations

    all_articles = []
    total_ids_to_process = len(pubmed_ids)
    for i, pubmed_id in enumerate(pubmed_ids):
        if len(all_articles) >= max_docs:
            print(f"\n🎯 Đã đạt mục tiêu {max_docs} bài báo. Dừng lại.")
            break

        print(f"📄 Đang xử lý bài báo {len(all_articles) + 1}/{max_docs} (ID nguồn {i+1}/{total_ids_to_process}): PubMed ID {pubmed_id}")

        max_retries = 3
        retry_delay = 2  # giây
        for attempt in range(max_retries):
            try:
                # Tạm nghỉ giữa các lần gọi API để không vi phạm giới hạn
                time.sleep(0.35)

                handle = Entrez.efetch(db="pubmed", id=pubmed_id, rettype="xml", retmode="xml")
                article_xml = handle.read()
                handle.close()

                soup = BeautifulSoup(article_xml, "xml")

                article_title_elem = soup.find("ArticleTitle")
                title = clean_text(article_title_elem.get_text() if article_title_elem else "")

                if not title:
                    print(f"⚠️ Bỏ qua PubMed ID {pubmed_id} do thiếu tiêu đề.")
                    break  # Lỗi dữ liệu, không cần thử lại

                # --- Trích xuất tất cả dữ liệu ---
                authors = get_authors(soup)
                publication_date = get_publication_date(soup)
                full_text = unidecode(get_full_text(soup))
                journal_title = get_journal_title(soup)
                mesh_terms = get_mesh_terms(soup)
                
                # Lấy dữ liệu trích dẫn (yêu cầu API riêng)
                citations = get_citation_data(pubmed_id)

                all_articles.append({
                    "pubmed_id": pubmed_id,
                    "title": title,
                    "authors": authors,
                    "publication_date": publication_date,
                    "journal": journal_title,
                    "abstract": full_text,
                    "mesh_terms": mesh_terms,
                    "citations": citations # Gồm 'cited_by' và 'references'
                })
                print(f"✅ Đã thêm: {title[:50]}...")
                
                # Lưu theo lô
                if len(all_articles) % batch_size == 0 or len(all_articles) == max_docs:
                    print(f"\n💾 Đang lưu lô. Tổng số bài báo đã lưu: {len(all_articles)}")
                    save_articles_to_json(all_articles, "articles.json")
                    print(f"✅ Đã lưu thành công.\n")
                
                break  # Thoát khỏi vòng lặp retry khi thành công

            except (URLError, socket.timeout) as net_err:
                print(f"⚠️ Lỗi mạng hoặc timeout khi xử lý ID {pubmed_id}: {net_err}.")
                if attempt < max_retries - 1:
                    print(f"Thử lại sau {retry_delay} giây... (Lần thử {attempt + 2}/{max_retries})")
                    time.sleep(retry_delay)
                else:
                    print(f"❌ Không thể tải PubMed ID {pubmed_id} sau {max_retries} lần thử. Bỏ qua.")
            except Exception as e:
                print(f"⚠️ Lỗi không xác định khi xử lý ID {pubmed_id}: {e}.")
                break # Lỗi lạ, bỏ qua để tránh vòng lặp vô hạn

    # Lưu lần cuối cho các bài báo còn lại
    if all_articles:
        print("\n💾 Thực hiện lưu lần cuối...")
        save_articles_to_json(all_articles, "articles.json")
    
    return all_articles
    
def save_articles_to_json(articles, filename):
    """Lưu danh sách bài báo vào file JSON một cách an toàn."""
    temp_filename = f"{filename}.tmp"
    try:
        with open(temp_filename, "w", encoding="utf-8") as f:
            json.dump(articles, f, ensure_ascii=False, indent=4)
        # Nếu ghi thành công, thay thế file gốc
        import os
        os.replace(temp_filename, filename)
    except IOError as e:
        print(f"❌ Lỗi khi ghi file: {e}")

def normalize_text(text):
    # Hàm này có vẻ không được sử dụng, nhưng vẫn giữ lại
    if not text:
        return ""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if unicodedata.category(char) != "Zs" or char == " ")
    return " ".join(text.split())
# --- MAIN ---
if __name__ == "__main__":
    print("============== BẮT ĐẦU TẢI DỮ LIỆU ===============")
    all_articles = fetch_pubmed_articles_by_date(
        "2023/01/01", 
        "2023/12/31", 
        max_docs=500, 
        batch_size=50
    )
        
    if all_articles:
        print(f"\n🎉 Hoàn tất. Tổng cộng {len(all_articles)} bài báo đã được xử lý và lưu vào articles.json")
    else:
        print("\nKhông có bài báo nào được tìm thấy hoặc lưu lại.")
