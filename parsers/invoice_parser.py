import re

class InvoiceParser:

    def __init__(self, ocr_results):
        self.raw_data = ocr_results
        self.texts = []
        self.boxes = []
        
        if not ocr_results:
            return
            
        # 兼容最新 PaddleX 格式的字典返回
        if isinstance(ocr_results, dict) and "rec_texts" in ocr_results:
            self.texts = [str(t) for t in ocr_results["rec_texts"]]
            self.boxes = ocr_results.get("rec_polys", [])
            return
            
        # 兼容旧版本 PaddleOCR 列表返回
        for item in ocr_results:
            try:
                if isinstance(item, list) and len(item) == 2 and isinstance(item[1], tuple):
                    self.texts.append(item[1][0])
                    self.boxes.append(item[0])
                elif isinstance(item, tuple) and len(item) == 2:
                    self.texts.append(item[0])
                    self.boxes.append([])
                else:
                    self.texts.append(str(item))
                    self.boxes.append([])
            except Exception:
                pass

    def _extract_by_regex(self, pattern):
        """使用正则全局搜索提取"""
        for text in self.texts:
            match = re.search(pattern, text)
            if match:
                return match.group(0)
        return ""

    def _find_recent_right(self, keyword):
        """找到包含关键词所在文本框或其邻近后续文本"""
        for i, text in enumerate(self.texts):
            if keyword in text:
                # 尝试从文本内剔除修饰词
                val = text.replace(keyword, "").replace("名称:", "").replace("名称：", "").replace(":", "").replace("：", "").strip()
                if val:
                    return val
                # 未分离则取下一个文本候选
                if i + 1 < len(self.texts):
                    return self.texts[i+1].strip()
        return ""

    def _find_recent_right_tax_id(self, keyword):
        """找寻关键词后临近的税号（15-20位英数字）"""
        for i, text in enumerate(self.texts):
            if keyword in text:
                for j in range(i, min(i+4, len(self.texts))):
                    match = re.search(r"([0-9A-Z]{15,20})", self.texts[j])
                    if match:
                        return match.group(1)
        return ""

    def _extract_all_regex(self, pattern):
        matches = []
        for text in self.texts:
            for m in re.finditer(pattern, text):
                matches.append(m.group(0) if not m.groups() else m.group(1))
        return matches

    def _extract_all_amounts(self):
        amounts = []
        for text in self.texts:
            clean_text = text.replace(' ', '').replace(',', '')
            for m in re.finditer(r"[¥￥]?(\d+\.\d{2})", clean_text):
                try:
                    amounts.append(float(m.group(1)))
                except Exception:
                    pass
        return sorted(amounts, reverse=True)

    def parse(self):
        result = {
            "invoice_type": "增值税发票",
            "invoice_no": self._extract_by_regex(r"\d{20}|\d{8,12}"),
            "date": self._extract_by_regex(r"\d{4}年\d{1,2}月\d{1,2}日|\d{4}-\d{2}-\d{2}"),
            
            "buyer_name": "",
            "seller_name": "",
            "project_name": "",
            
            "total_amount": 0.0,
            "remark": self._extract_remark(),
            "issuer": self._find_recent_right("开票人")
        }

        # 提取所有的 名称 和新版数电票左右排版
        names = []
        for t in self.texts:
            if "名称" in t:
                val = t.replace("名称:", "").replace("名称：", "").replace("名称", "").strip()
                if val and len(val) >= 2:
                    names.append(val)
        
        if names:
            result["buyer_name"] = names[0]
        if len(names) > 1:
            result["seller_name"] = names[1]
            
        # 提取项目名称：国税局开具的发票，项目名称常带有星号包裹的类目
        # 格式1：*企业管理服务*物业管理（以星号开头）
        # 格式2：现代服务*管理费（OCR 漏掉了开头星号，星号在中间）
        project_name_str = ""
        start_idx = -1
        # 需要跳过的表头词汇（它们也包含"项目名称"但不是实际数据）
        SKIP_HEADERS = {"项目名称", "规格型号", "单位", "数量", "单价", "金额", "税额", "税率/征收率"}
        for idx, t in enumerate(self.texts):
            if t.strip() in SKIP_HEADERS:
                continue
            if "*" in t or "＊" in t:
                project_name_str = t
                start_idx = idx
                break
        
        # 解决项目名称跨行断裂（如 "服务" 掉到下一行）的问题
        # 关键修复：使用黑名单过滤"单位"列词汇，找到合法续词后立即停止（只拼一次）
        if start_idx != -1:
            # 单位词汇黑名单：这些词属于发票的"单位"列，不属于项目名称
            UNIT_BLACKLIST = {
                "立方米", "平方米", "千瓦时", "度", "吨", "箱", "件", "瓶",
                "桶", "袋", "盒", "套", "个", "台", "辆", "次", "项",
                "千克", "公斤", "克", "升", "张", "本", "册", "份",
                "米", "条", "块", "对", "双", "批", "卷"
            }
            # 表格表头词汇黑名单
            HEADER_BLACKLIST = {
                "规格型号", "单位", "数量", "单价", "金额", "税额",
                "税率", "征收率", "税率/征收率", "合计", "合", "计"
            }
            for i in range(start_idx + 1, min(start_idx + 6, len(self.texts))):
                t = self.texts[i].strip()
                # 遇到合计/价税行立即停止
                if t in HEADER_BLACKLIST or "价税" in t or "小写" in t:
                    break
                # 跳过含数字/金额/税率符号的行
                if re.search(r"[\d￥¥%]", t):
                    continue
                # 跳过单位黑名单词
                if t in UNIT_BLACKLIST:
                    continue
                # 跳过纯英文或过短的词（英文单位 m、kg 等）
                if len(t) < 2 or not re.search(r'[\u4e00-\u9fa5]', t):
                    continue
                # 找到合法的后续词：拼接后立即停止，不再继续扫描（防止过度扩展）
                project_name_str += t
                break

            # 去除混入的不动产权证号等内容，如 "粤（2019）广州市..."
            project_name_str = re.sub(
                r'[粤京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵青藏川宁琼][（\(]\d{4}[）\)].*',
                '', project_name_str
            )
            result["project_name"] = project_name_str

        # 金额处理：优先读取"（小写）¥XX"这一行，这才是真正的价税合计
        result["total_amount"] = self._extract_total_amount()

        return result

    def _extract_total_amount(self):
        """精准提取价税合计：优先找（小写）标记行，其次找"价税合计"之后的数字"""
        # 策略1：直接找含"小写"标记的行，里面的金额最可靠（如 "（小写）¥4.40"）
        for t in self.texts:
            if "小写" in t:
                m = re.search(r"[¥￥]([\d,]+\.\d{2})", t.replace(",", ""))
                if m:
                    return float(m.group(1))
        # 策略2：找"价税合计"关键词，取其同行或下两行的金额
        for i, t in enumerate(self.texts):
            if "价税合计" in t:
                for j in range(i, min(i + 3, len(self.texts))):
                    m = re.search(r"[¥￥]([\d,]+\.\d{2})", self.texts[j].replace(",", ""))
                    if m:
                        return float(m.group(1))
        # 兜底：取所有金额中的最大值
        amounts = []
        for t in self.texts:
            for m in re.finditer(r"[¥￥]([\d,]+\.\d{2})", t.replace(",", "")):
                try:
                    amounts.append(float(m.group(1)))
                except Exception:
                    pass
        return max(amounts) if amounts else 0.0

    def _extract_remark(self):
        # 备注信息的终极提取法：备注栏处于"金额合计行"与"开票人行"的正中间
        idx_bottom = len(self.texts)
        for idx, t in enumerate(self.texts):
            if "开票人" in t or "收款人" in t or "复核" in t:
                idx_bottom = idx
                break
                
        idx_top = -1
        # 倒序查找最后一笔金额合计行，作为备注框的上边界
        for idx in range(idx_bottom - 1, -1, -1):
            t = self.texts[idx]
            if "小写" in t or "价税合计" in t or "¥" in t or "￥" in t or "圆整" in t:
                idx_top = idx
                break
                
        if idx_top != -1 and idx_bottom != -1 and idx_top < idx_bottom:
            remarks = []
            for i in range(idx_top + 1, idx_bottom):
                t = self.texts[i]
                if t.strip() in ["备注", "备 注"]:
                    continue
                # 清理自带的备注表头符号
                val = t.replace("备注:", "").replace("备注：", "").replace("备注", "").strip()
                if val:
                    remarks.append(val)
            return " ".join(remarks)
            
        return ""
