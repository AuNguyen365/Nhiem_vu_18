
import re
import csv
import json
import unicodedata
from pathlib import Path
from collections import Counter
from datetime import datetime
from playwright.sync_api import sync_playwright


# CẤU HÌNH

BASE_DIR = Path(__file__).resolve().parent

DICTIONARY_FILE = BASE_DIR / "tu_dien.json"
COMMENTS_FILE = BASE_DIR / "binh_luan.txt"
CSV_FILE = BASE_DIR / "tu_viet_tat_theo_video.csv"


# TỪ ĐIỂN VIẾT TẮT

ABBREVIATIONS = {
    "k": "không",
    "ko": "không",
    "kh": "không",
    "khum": "không",
    "hok": "không",
    "ntn": "như thế nào",
    "bt": "bình thường / biết",
    "bth": "bình thường",
    "mik": "mình",
    "mk": "mình",
    "bn": "bạn / bao nhiêu",
    "mn": "mọi người",
    "mng": "mọi người",
    "đc": "được",
    "dc": "được",
    "cx": "cũng",
    "vs": "với",
    "j": "gì",
    "r": "rồi",
    "v": "vậy",
    "z": "vậy",
    "t": "tôi / tao",
    "b": "bạn",
    "ny": "người yêu",
    "nyc": "người yêu cũ",
    "rep": "trả lời",
    "ib": "nhắn tin",
    "cmt": "bình luận",
    "ad": "quản trị viên",
    "ac": "anh chị",
    "tks": "cảm ơn",
    "thx": "cảm ơn",
    "sr": "xin lỗi",
    "xl": "xin lỗi",
    "trc": "trước",
    "hnay": "hôm nay",
    "bh": "bây giờ / bao giờ",
    "h": "giờ",
    "cg": "cũng",
    "ms": "mới",
    "ng": "người",
    "cty": "công ty",
    "sp": "sản phẩm",
    "vd": "ví dụ",
    "qt": "quan trọng",
    "kb": "kết bạn / không biết",
    "tl": "trả lời",
    "nt": "nhắn tin",
    "ae": "anh em",
    "chx": "chưa",
    "jz": "gì vậy",
    "s": "sao",
    "dt": "điện thoại",
    "đt": "điện thoại",
    "đg": "đang",
    "tg": "thời gian",
    "thg": "tháng / thằng",
    "sv": "sinh viên",
    "hs": "học sinh",
    "gv": "giáo viên",
    "hp": "hạnh phúc",
    "hn": "Hà Nội",
    "sg": "Sài Gòn",
    "vl": "từ cảm thán",
    "vcl": "từ cảm thán"
}


# ĐỌC VÀ LƯU TỪ ĐIỂN

def load_dictionary():
    if DICTIONARY_FILE.exists():
        with open(
            DICTIONARY_FILE,
            "r",
            encoding="utf-8"
        ) as file:
            ABBREVIATIONS.update(json.load(file))


def save_dictionary():
    with open(
        DICTIONARY_FILE,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            ABBREVIATIONS,
            file,
            ensure_ascii=False,
            indent=4
        )


# LẤY TIÊU ĐỀ VIDEO

def get_video_title(page):
    selectors = [
        '[data-e2e="browse-video-desc"]',
        '[data-e2e="video-desc"]'
    ]

    for selector in selectors:
        try:
            element = page.locator(selector)

            if element.count() > 0:
                title = element.first.inner_text(
                    timeout=3000
                ).strip()

                if title:
                    return title

        except Exception:
            continue

    try:
        meta = page.locator('meta[property="og:title"]')

        if meta.count() > 0:
            title = meta.first.get_attribute("content")

            if title:
                return title.strip()

    except Exception:
        pass

    return page.title().strip() or "Video TikTok"


# THU THẬP BÌNH LUẬN

def collect_comments(url, max_scroll=100):
    collected = Counter()
    all_comments = []

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=False
        )

        page = browser.new_page()

        try:
            page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=60000
            )

            input(
                "\nMở phần bình luận trên trình duyệt, "
                "sau đó nhấn Enter..."
            )

            title = get_video_title(page)

            print(f"\nTiêu đề video: {title}")

            custom_title = input(
                "Nhập tiêu đề khác nếu cần "
                "(Enter để giữ nguyên): "
            ).strip()

            if custom_title:
                title = custom_title

            selector = '[data-e2e="comment-level-1"]'
            comments = page.locator(selector)

            unchanged = 0

            for i in range(max_scroll):

                texts = comments.all_inner_texts()

                batch = Counter(
                    text.strip()
                    for text in texts
                    if text.strip()
                )

                new_comments = batch - collected

                all_comments.extend(
                    new_comments.elements()
                )

                collected |= batch

                print(
                    f"Lần cuộn {i + 1}: "
                    f"{len(all_comments)} bình luận"
                )

                if not new_comments:
                    unchanged += 1
                else:
                    unchanged = 0

                if unchanged >= 5:
                    break

                if comments.count() > 0:
                    try:
                        comments.last.scroll_into_view_if_needed(
                            timeout=5000
                        )

                        comments.last.hover(timeout=5000)

                        page.mouse.wheel(0, 1200)

                    except Exception:
                        pass

                page.wait_for_timeout(2000)

        finally:
            browser.close()

    return title, all_comments


# TIỀN XỬ LÝ VĂN BẢN

def preprocess(text):
    text = unicodedata.normalize("NFC", text)

    text = re.sub(r"https?://\S+", "", text)

    text = re.sub(r"[@#]\S+", "", text)

    words = re.findall(r"[^\W\d_]+", text)

    return words


# NHẬN DIỆN TỪ VIẾT TẮT

def is_abbreviation(word):

    if word.lower() in ABBREVIATIONS:
        return True

    if (
        2 <= len(word) <= 8
        and re.fullmatch(
            r"[bcdfghjklmnpqrstvwxyzđ]+",
            word.lower()
        )
    ):
        return True

    if (
        2 <= len(word) <= 5
        and word.isascii()
        and word.isupper()
    ):
        return True

    return False


# THỐNG KÊ TỪ VIẾT TẮT

def extract_abbreviations(comments):
    results = Counter()

    for comment in comments:

        words = preprocess(comment)

        for word in words:

            if is_abbreviation(word):
                results[word.lower()] += 1

    return results


# TÌM BÌNH LUẬN MẪU

def find_examples(word, comments):
    examples = []

    for comment in comments:

        words = preprocess(comment.lower())

        if word in words:

            if comment not in examples:
                examples.append(comment)

        if len(examples) >= 3:
            break

    return examples


# LƯU BÌNH LUẬN THEO VIDEO

def save_comments(title, url, comments):

    with open(
        COMMENTS_FILE,
        "a",
        encoding="utf-8"
    ) as file:

        file.write("\n" + "=" * 80 + "\n")

        file.write(f"TIÊU ĐỀ: {title}\n")

        file.write(f"LINK: {url}\n")

        file.write(
            f"Ngày thu thập: "
            f"{datetime.now():%d/%m/%Y %H:%M:%S}\n"
        )

        file.write(
            f"Tổng số bình luận: {len(comments)}\n"
        )

        file.write("=" * 80 + "\n\n")

        for index, comment in enumerate(
            comments,
            start=1
        ):
            file.write(f"{index}. {comment}\n")

        file.write("\n")

    print("\nĐã lưu bình luận vào binh_luan.txt")


# XỬ LÝ NGHĨA TỪ VIẾT TẮT

def process_meaning(word, count, examples):

    meaning = ABBREVIATIONS.get(word, "")

    if meaning:
        return meaning, "Đã có trong từ điển"

    print("\n" + "-" * 50)

    print(f"Phát hiện từ mới: {word}")

    print(f"Số lần xuất hiện: {count}")

    print("Bình luận chứa từ viết tắt:")

    for example in examples:
        print(f"- {example}")

    meaning = input(
        f"Nhập nghĩa của '{word}' "
        "(Enter để bỏ qua): "
    ).strip()

    if meaning:

        ABBREVIATIONS[word] = meaning

        save_dictionary()

        print("Đã bổ sung vào từ điển!")

        return meaning, "Từ mới đã bổ sung"

    return "Chưa xác định", "Cần kiểm tra"


# AN TOÀN DỮ LIỆU CSV

def safe_csv(value):
    if isinstance(value, str):
        if value.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + value

    return value


# XUẤT CSV THEO VIDEO

def export_csv(title, url, results, comments):

    rows = []

    for stt, (word, count) in enumerate(
        results.most_common(),
        start=1
    ):

        examples = find_examples(word, comments)

        meaning, status = process_meaning(
            word,
            count,
            examples
        )

        rows.append([
            stt,
            word,
            meaning,
            count,
            " | ".join(examples),
            status
        ])

    encoding = (
        "utf-8"
        if CSV_FILE.exists() and CSV_FILE.stat().st_size > 0
        else "utf-8-sig"
    )

    with open(
        CSV_FILE,
        "a",
        encoding=encoding,
        newline=""
    ) as file:

        writer = csv.writer(file)

        writer.writerow([])

        writer.writerow([
            safe_csv(f"TIÊU ĐỀ: {title}")
        ])

        writer.writerow([f"LINK: {url}"])

        writer.writerow([
            f"Ngày thu thập: "
            f"{datetime.now():%d/%m/%Y %H:%M:%S}"
        ])

        writer.writerow([
            f"Tổng số bình luận: {len(comments)}"
        ])

        writer.writerow([
            "STT",
            "Từ viết tắt",
            "Nghĩa đầy đủ",
            "Số lần xuất hiện",
            "Bình luận mẫu",
            "Trạng thái"
        ])

        for row in rows:
            writer.writerow([
                safe_csv(value) for value in row
            ])

        writer.writerow([])

    print("\nĐã lưu vào tu_viet_tat_theo_video.csv")


# CHƯƠNG TRÌNH CHÍNH

def main():

    load_dictionary()

    print("=" * 60)
    print("THU THẬP TỪ VIẾT TẮT TRÊN TIKTOK")
    print("=" * 60)

    print(
        f"Số từ hiện có trong từ điển: "
        f"{len(ABBREVIATIONS)}"
    )

    while True:

        print("\n" + "=" * 60)

        url = input(
            "Nhập link TikTok (0 để thoát): "
        ).strip()

        if url == "0":

            save_dictionary()

            print("\nĐã kết thúc chương trình!")

            break

        if not url:
            continue

        if not url.startswith((
            "https://www.tiktok.com/",
            "https://tiktok.com/",
            "https://vt.tiktok.com/",
            "https://vm.tiktok.com/"
        )):
            print("Link TikTok không hợp lệ!")
            continue

        try:

            title, comments = collect_comments(url)

            if not comments:
                print("Không thu thập được bình luận!")
                continue

            print(
                f"\nTổng số bình luận: {len(comments)}"
            )

            save_comments(title, url, comments)

            results = extract_abbreviations(comments)

            print(
                f"Số từ viết tắt tìm được: "
                f"{len(results)}"
            )

            export_csv(
                title,
                url,
                results,
                comments
            )

            save_dictionary()

            print("\nTHU THẬP HOÀN TẤT!")

            print(
                f"Tổng số từ trong từ điển: "
                f"{len(ABBREVIATIONS)}"
            )

        except Exception as error:

            print(f"\nĐã xảy ra lỗi: {error}")


if __name__ == "__main__":
    main()
