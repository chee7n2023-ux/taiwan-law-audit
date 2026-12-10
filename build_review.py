"""Preserve selected case checks separately from raw algorithm results; curated evidence, not lawyer review."""
from pathlib import Path
import audit_v02 as a
import audit as b
import sys
p=Path(__file__).parent/'results'
rows={r['id']:r for name in ['triaged_references.csv','triaged_observations.csv'] for r in a.readcsv(p/name)}
# Online checks performed 2026-12-10; snapshot-only historical details expressly labeled.
checks={
'V02-00145':('文字與刪除狀態已交叉核對','同法第25條仍明列違反第29條的罰鍰；第29條已刪除，XML沿革記錄2012-08-08公布刪除。實際法律效果須查人體研究法與立法理由。','https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=L0020164'),
'V02-00182':('文字與條號狀態已交叉核對','來源第5條準用舊名稱下的第15-1條第1項；現名辦法2025-03-06修正名稱及全文，無第15-1條，現行第18條第1項列相同八類用途及附件一要求；須再核對歷史版本與適用關係。','https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=D0070237 | https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=O0050082'),
'OBS-00118':('項次與語義錯引已交叉核對','強迫入學條例第1條仍援引國民教育法第2條第2項；2023-06-21修正之第2條只有一項且規範主管機關，第3條規範強迫入學另以法律定之。不能只靠排版行數判斷，已查兩份官方原文。','https://edu.law.moe.gov.tw/LawContent.aspx?id=FL008928 | https://edu.law.moe.gov.tw/LawContent.aspx?id=FL008927'),
'OBS-00365':('重複字原文已交叉核對','法務部與台北市法規資料庫均顯示或或大專校院；疑似文字重複，尚未查原始發布公報。','https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=H0120073 | https://laws.gov.taipei/Law/LawSearch/LawArticleContent/FL073014'),
'OBS-00437':('重複字原文已交叉核對','法務部資料顯示本基金之之孳息收入；疑似文字重複，尚未查原始發布公報。','https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=J0140002'),
'V02-00342':('解析反例：指涉未定','第15條無明示法名；同細則第14及16條均明示本法第50條，合理解讀為傳染病防治法而非細則自身；不得當作自引錯誤。','https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=L0050003'),
'V02-00090':('例外條款：仍待法律複核','來源第33條係排除公司法第420條適用，不可等同依已刪除條文積極授權；來源文字已線上核對，目標狀態依XML。','https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=G0380058'),
'OBS-00113':('語法反例','應應募人之請求＝應（依）應募人之請求，應募人為一詞；僅依快照文字判定為正常語法，不是重複字錯誤。',''),
'OBS-00080':('歷史日期反例','地籍清理條例第28條以前期登記日期限定適用標的，並非要求在制定之前完成申請；僅依快照文字判定。',''),
}
out=[]
for id,(status,note,urls) in checks.items():
    r=rows[id];out.append(dict(id=id,kind=r['kind'],source_name=r['source_name'],source_article=r['source_article'],source_url=r['source_url'],matched_text=r['matched_text'],context=r['context'],target_name=r.get('target_name',''),target_article=r.get('target_article',''),target_url=r.get('target_url',''),review_result=status,review_note=note,online_sources=urls,review_date='2026-12-10',independent_legal_review='未進行'))
a.write(p/'reviewed_cases.csv',out)
