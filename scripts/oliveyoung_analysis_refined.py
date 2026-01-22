"""
올리브영 성수 2F 매장 분석 리포트 생성 스크립트 (개선 버전)
분석 기준일: 2025-01-01
데이터베이스: plusinsight_oliveyoung_seongsu_2f
"""

import clickhouse_connect
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import sys
import os

# Windows 콘솔 인코딩 설정
if sys.platform == 'win32':
    os.system('chcp 65001 > nul')

# ClickHouse 연결 설정
CLICKHOUSE_HOST = '192.168.49.157'
CLICKHOUSE_PORT = 8123
CLICKHOUSE_USER = 'elastic'
CLICKHOUSE_PASSWORD = 'R30LY9uRR0Vetp7w6Dzl'
CLICKHOUSE_DB = 'plusinsight_oliveyoung_seongsu_2f'

# 분석 기준일
ANALYSIS_DATE = '2025-01-01'


class OliveYoungAnalyzer:
    def __init__(self):
        """ClickHouse 클라이언트 초기화"""
        try:
            self.client = clickhouse_connect.get_client(
                host=CLICKHOUSE_HOST,
                port=CLICKHOUSE_PORT,
                username=CLICKHOUSE_USER,
                password=CLICKHOUSE_PASSWORD,
                database=CLICKHOUSE_DB
            )
            print(f"[OK] 데이터베이스 연결 성공: {CLICKHOUSE_DB}")
        except Exception as e:
            print(f"[ERROR] 데이터베이스 연결 실패: {e}")
            raise
        
    def get_visitor_stats(self) -> Optional[tuple]:
        """1-1) 방문객수 분석"""
        query = f"""
        WITH
          10 AS purchase_conversion_threshold_sec,
          purchase_conversion_threshold_sec * 1000 AS purchase_conversion_threshold_ms,
        
        /* 어제 방문객수 + 전주 동일 요일 방문객수 */
        visitors AS (
          SELECT
            li.date AS dt,
            uniqExact(li.person_seq) AS visitors
          FROM line_in_out_individual AS li
          INNER JOIN line AS l
            ON li.triggered_line_id = l.id
          WHERE
            li.in_out = 'IN'
            AND li.is_staff = 0
            AND l.entrance = 1
            AND li.date IN ('{ANALYSIS_DATE}', toDate('{ANALYSIS_DATE}') - 7)
          GROUP BY dt
        ),
        
        /* 어제 구매자수: counter 존에서 threshold 이상 체류한 사람 */
        buyers_yday AS (
          SELECT
            COUNT(DISTINCT person_seq) AS buyers
          FROM (
            SELECT
              zdr.person_seq,
              min(zdr.end_time) AS min_end_time
            FROM zone_dwell_range AS zdr
            INNER JOIN (
              SELECT id
              FROM zone
              WHERE arrayExists(x -> lowerUTF8(x) = lowerUTF8('counter'), keywords)
            ) AS z
              ON zdr.triggered_zone_id = z.id
            WHERE
              toDate(zdr.end_time) = '{ANALYSIS_DATE}'
              AND zdr.is_staff = 0
              AND toUnixTimestamp64Milli(zdr.end_time) - toUnixTimestamp64Milli(zdr.start_time) >= purchase_conversion_threshold_ms
            GROUP BY
              zdr.person_seq
          )
        )
        
        SELECT
          /* 방문객 */
          maxIf(visitors, dt = '{ANALYSIS_DATE}') AS visitors_today,
          maxIf(visitors, dt = toDate('{ANALYSIS_DATE}') - 7) AS visitors_last_week,
          /* 구매자 */
          (SELECT buyers FROM buyers_yday) AS buyers_today,
          /* 구매전환율 = 구매자/방문객 */
          round(buyers_today * 100.0 / nullIf(visitors_today, 0), 2) AS purchase_conversion_rate_pct,
          /* 증감 */
          visitors_today - visitors_last_week AS visitor_diff,
          round((visitors_today - visitors_last_week) * 100.0 / nullIf(visitors_last_week, 0), 2) AS visitor_change_pct
        FROM visitors
        """
        
        try:
            result = self.client.query(query)
            return result.result_rows[0] if result.result_rows else None
        except Exception as e:
            print(f"[ERROR] 방문객수 쿼리 실패: {e}")
            return None
    
    def get_main_visitor_segment(self) -> Optional[tuple]:
        """1-2) 주요 방문층 분석"""
        query = f"""
        SELECT 
            CASE 
                WHEN dt.gender = '0' THEN '남성'
                WHEN dt.gender = '1' THEN '여성'
                ELSE '알 수 없음'
            END AS gender,
            CASE 
                WHEN dt.age BETWEEN 0 AND 9 THEN '0-9세'
                WHEN dt.age BETWEEN 10 AND 19 THEN '10대'
                WHEN dt.age BETWEEN 20 AND 29 THEN '20대'
                WHEN dt.age BETWEEN 30 AND 39 THEN '30대'
                WHEN dt.age BETWEEN 40 AND 49 THEN '40대'
                WHEN dt.age BETWEEN 50 AND 59 THEN '50대'
                WHEN dt.age >= 60 THEN '60세 이상'
                ELSE '알 수 없음'
            END AS age_group,
            uniqExact(li.person_seq) AS visitor_count
        FROM line_in_out_individual li
        LEFT JOIN detected_time dt 
            ON li.person_seq = dt.person_seq 
           AND li.date = dt.date
        LEFT JOIN line l 
            ON li.triggered_line_id = l.id
        WHERE
            li.date = '{ANALYSIS_DATE}'
            AND li.is_staff = 0
            AND l.entrance = 1
            AND li.in_out = 'IN'
        GROUP BY
            gender, age_group
        ORDER BY
            visitor_count DESC
        LIMIT 1
        """
        
        try:
            result = self.client.query(query)
            return result.result_rows[0] if result.result_rows else None
        except Exception as e:
            print(f"[ERROR] 주요 방문층 쿼리 실패: {e}")
            return None
    
    def get_peak_hour(self) -> Optional[tuple]:
        """1-3) 피크 시간 분석"""
        query = f"""
        SELECT 
            toHour(dt.person_first_detected) as hour,
            uniqExact(li.person_seq) AS visitor_count
        FROM line_in_out_individual li
        LEFT JOIN detected_time dt 
            ON li.person_seq = dt.person_seq 
           AND li.date = dt.date
        LEFT JOIN line l 
            ON li.triggered_line_id = l.id
        WHERE
            li.date = '{ANALYSIS_DATE}'
            AND li.is_staff = 0
            AND l.entrance = 1
            AND li.in_out = 'IN'
        GROUP BY
            hour
        ORDER BY
            visitor_count DESC
        LIMIT 1
        """
        
        try:
            result = self.client.query(query)
            return result.result_rows[0] if result.result_rows else None
        except Exception as e:
            print(f"[ERROR] 피크 시간 쿼리 실패: {e}")
            return None
    
    def get_top_visited_zone(self) -> Optional[tuple]:
        """2-1) 방문수가 가장 많은 구역"""
        query = f"""
        WITH 
          1 AS use_keywords_filter,
          ['vpsZone'] AS filter_keywords
        
        SELECT 
            z.name AS zone_name,
            COUNT(DISTINCT zioi.person_seq) AS unique_visitors,
            COUNT(zioi.person_seq) AS total_visits
        FROM zone_in_out_individual AS zioi
        JOIN zone AS z 
            ON zioi.triggered_zone_id = z.id
        WHERE 
            zioi.in_out = 'IN'
            AND zioi.date = '{ANALYSIS_DATE}'
            AND zioi.is_staff = false
            AND (use_keywords_filter = 1 AND hasAny(z.keywords, filter_keywords))
        GROUP BY 
            z.name
        ORDER BY 
            unique_visitors DESC
        LIMIT 1
        """
        
        try:
            result = self.client.query(query)
            return result.result_rows[0] if result.result_rows else None
        except Exception as e:
            print(f"[ERROR] 방문수 많은 구역 쿼리 실패: {e}")
            return None
    
    def get_top_attention_zone(self) -> Optional[tuple]:
        """2-2) 관심도가 가장 높은 구역 (3초 이상 체류)"""
        query = f"""
        WITH 
          1 AS use_keywords_filter,
          ['vpsZone'] AS filter_keywords,
          
        -- 체류 정보 상세
        detailed_zone_stay AS (
            SELECT 
                s.person_seq,
                s.date,
                s.start_time,
                s.end_time,
                z.id AS zone_id,
                z.name,
                (toUnixTimestamp(s.end_time) - toUnixTimestamp(s.start_time)) AS duration
            FROM stay AS s
            ARRAY JOIN arrayEnumerate(s.zone_ids) AS idx
            JOIN zone AS z 
                ON arrayElement(s.zone_ids, idx) = z.id
            WHERE 
                s.date = '{ANALYSIS_DATE}'
                AND (use_keywords_filter = 1 AND hasAny(z.keywords, filter_keywords))
                AND is_staff != true
        ),
        
        -- 3초 이상 체류자 수
        stay_duration_info AS (
            SELECT 
                dsz.zone_id,
                dsz.name,
                COUNT(DISTINCT CASE WHEN dsz.duration >= 3 THEN dsz.person_seq END) AS people_count_3sec
            FROM detailed_zone_stay AS dsz
            GROUP BY 
                dsz.zone_id, 
                dsz.name
        ),
        
        -- 방문자 정보
        visitor_info AS (
            SELECT 
                z.id AS zone_id,
                z.name,
                COUNT(DISTINCT zioi.person_seq) AS unique_visitors
            FROM zone_in_out_individual AS zioi
            JOIN zone AS z 
                ON zioi.triggered_zone_id = z.id
            WHERE 
                zioi.in_out = 'IN'
                AND zioi.date = '{ANALYSIS_DATE}'
                AND zioi.is_staff = false
                AND (use_keywords_filter = 1 AND hasAny(z.keywords, filter_keywords))
            GROUP BY 
                z.id, 
                z.name
        )
        
        SELECT 
            vi.name AS zone_name,
            vi.unique_visitors AS visit_count,
            COALESCE(sdi.people_count_3sec, 0) AS stay_count,
            round(COALESCE(sdi.people_count_3sec, 0) * 100.0 / nullIf(vi.unique_visitors, 0), 2) AS attention_rate_pct
        FROM visitor_info vi
        LEFT JOIN stay_duration_info sdi 
            ON vi.zone_id = sdi.zone_id
        WHERE attention_rate_pct > 0
        ORDER BY 
            attention_rate_pct DESC
        LIMIT 1
        """
        
        try:
            result = self.client.query(query)
            return result.result_rows[0] if result.result_rows else None
        except Exception as e:
            print(f"[ERROR] 관심도 높은 구역 쿼리 실패: {e}")
            return None
    
    def generate_report(self) -> str:
        """전체 리포트 생성"""
        print("\n" + "=" * 80)
        print(f"올리브영 성수 2F 매장 분석 리포트")
        print(f"분석 기준일: {ANALYSIS_DATE}")
        print(f"데이터베이스: {CLICKHOUSE_DB}")
        print("=" * 80)
        
        report = []
        report.append("=" * 80)
        report.append(f"올리브영 성수 2F 매장 분석 리포트")
        report.append(f"분석 기준일: {ANALYSIS_DATE}")
        report.append(f"데이터베이스: {CLICKHOUSE_DB}")
        report.append("=" * 80)
        report.append("")
        
        # 데이터 저장용 딕셔너리
        analysis_data = {}
        
        # 1. 방문객 분석
        print("\n[1. 방문객 분석]")
        report.append("[1. 방문객 분석]")
        report.append("")
        
        # 1-1) 방문객수
        print("\n1-1) 방문객수")
        visitor_stats = self.get_visitor_stats()
        if visitor_stats and visitor_stats[0] is not None:
            visitors_today, visitors_last_week, buyers_today, conversion_rate, diff, change_pct = visitor_stats
            
            # None 값 처리
            if visitors_today is None or visitors_last_week is None:
                print("  데이터 없음")
                report.append("1-1) 방문객수")
                report.append("  데이터 없음")
                report.append("")
            else:
                # diff와 change_pct가 None일 수 있음
                diff = diff if diff is not None else 0
                change_pct = change_pct if change_pct is not None else 0.0
                
                # 증감 표현
                diff_text = "증가" if diff > 0 else "감소"
                change_text = "상승" if change_pct > 0 else "하락"
                
                message = (f"어제 방문객은 {visitors_today}명이며, "
                          f"전주 동일 요일 대비 {abs(diff)}명 {diff_text}하여 "
                          f"{abs(change_pct):.1f}% {change_text}했습니다. "
                          f"전주 같은 요일({visitors_last_week}명) 대비 {abs(diff)}명 방문객이 "
                          f"{diff_text}한 것으로 나타났습니다.")
                
                print(f"  {message}")
                report.append(f"1-1) 방문객수")
                report.append(f"  {message}")
                report.append("")
                
                analysis_data['visitors_today'] = visitors_today
                analysis_data['visitor_change_pct'] = change_pct
        else:
            print("  데이터 없음")
            report.append("1-1) 방문객수")
            report.append("  데이터 없음")
            report.append("")
        
        # 1-2) 주요 방문층
        print("\n1-2) 주요 방문층")
        main_segment = self.get_main_visitor_segment()
        if main_segment:
            gender, age_group, visitor_count = main_segment
            
            message = (f"주요 방문층은 {age_group} {gender}이며, "
                      f"방문 인원은 {visitor_count}명입니다. "
                      f"어제 가장 많이 방문한 고객층은 \"{age_group} {gender}\"으로 나타났습니다.")
            
            print(f"  {message}")
            report.append(f"1-2) 주요 방문층")
            report.append(f"  {message}")
            report.append("")
            
            analysis_data['top_segment'] = f"{age_group} {gender}"
        else:
            print("  데이터 없음")
            report.append("  데이터 없음")
            report.append("")
        
        # 1-3) 피크 시간
        print("\n1-3) 피크 시간")
        peak_hour = self.get_peak_hour()
        if peak_hour:
            hour, visitor_count = peak_hour
            
            message = (f"피크시간은 {hour}시이며, "
                      f"해당 시간대 방문객 수는 {visitor_count}명입니다. "
                      f"{hour}시에 방문객이 가장 많았습니다.")
            
            print(f"  {message}")
            report.append(f"1-3) 피크 시간")
            report.append(f"  {message}")
            report.append("")
            
            analysis_data['peak_hour'] = hour
        else:
            print("  데이터 없음")
            report.append("  데이터 없음")
            report.append("")
        
        # 2. 관심도 분석
        print("\n[2. 관심도 분석]")
        report.append("[2. 관심도 분석]")
        report.append("")
        
        # 2-1) 방문수가 가장 많은 구역
        print("\n2-1) 방문수가 가장 많은 구역")
        top_zone = self.get_top_visited_zone()
        if top_zone:
            zone_name, unique_visitors, total_visits = top_zone
            
            message = (f"인기 구역은 \"{zone_name}\"이며, "
                      f"고유 방문객은 {unique_visitors}명입니다. "
                      f"가장 많이 방문한 구역은 \"{zone_name}\"으로 나타났습니다.")
            
            print(f"  {message}")
            report.append(f"2-1) 방문수가 가장 많은 구역")
            report.append(f"  {message}")
            report.append("")
            
            analysis_data['top_zone'] = zone_name
        else:
            print("  데이터 없음")
            report.append("  데이터 없음")
            report.append("")
        
        # 2-2) 관심도가 가장 높은 구역
        print("\n2-2) 관심도가 가장 높은 구역")
        attention_zone = self.get_top_attention_zone()
        if attention_zone:
            zone_name, visit_count, stay_count, attention_rate = attention_zone
            
            message = (f"구역명은 \"{zone_name}\"이며, "
                      f"방문수는 {visit_count}명, "
                      f"머묾수는 {stay_count}명, "
                      f"관심도는 {attention_rate}% 입니다.")
            
            print(f"  {message}")
            report.append(f"2-2) 관심도가 가장 높은 구역")
            report.append(f"  {message}")
            report.append("")
            
            analysis_data['attention_zone'] = zone_name
            analysis_data['attention_rate'] = attention_rate
        else:
            print("  데이터 없음")
            report.append("  데이터 없음")
            report.append("")
        
        # 3. AI 운영 요약 및 제안
        print("\n[3. AI 운영 요약 및 제안]")
        report.append("[3. AI 운영 요약 및 제안]")
        report.append("")
        
        ai_summary = self.generate_ai_summary(analysis_data)
        print(ai_summary)
        report.append(ai_summary)
        report.append("")
        
        print("\n" + "=" * 80)
        print("리포트 생성 완료")
        print("=" * 80)
        
        report.append("=" * 80)
        report.append("리포트 생성 완료")
        report.append("=" * 80)
        
        return "\n".join(report)
    
    def generate_ai_summary(self, data: Dict[str, Any]) -> str:
        """AI 운영 요약 및 제안 생성"""
        summary = []
        
        # Insight
        summary.append("** Insight **")
        insights = []
        
        if 'visitor_change_pct' in data:
            change = data['visitor_change_pct']
            if change > 0:
                insights.append(f"전주 대비 방문객이 {abs(change):.1f}% 증가했습니다.")
            else:
                insights.append(f"전주 대비 방문객이 {abs(change):.1f}% 감소했습니다.")
        
        if 'top_segment' in data:
            insights.append(f"{data['top_segment']} 고객층의 방문이 상대적으로 많습니다.")
        
        if 'peak_hour' in data:
            insights.append(f"{data['peak_hour']}시에 방문객이 집중됩니다.")
        
        if 'top_zone' in data:
            insights.append(f"\"{data['top_zone']}\" 구역의 방문수가 높습니다.")
        
        if 'attention_zone' in data and 'attention_rate' in data:
            insights.append(f"\"{data['attention_zone']}\" 구역의 관심도가 {data['attention_rate']}%로 높습니다.")
        
        for insight in insights:
            summary.append(f"  - {insight}")
        
        summary.append("")
        
        # Action
        summary.append("** Action **")
        actions = []
        
        if 'top_segment' in data:
            actions.append(f"{data['top_segment']} 고객군을 타겟으로 한 상품 구성 및 프로모션 전략 강화를 모색합니다.")
        
        if 'peak_hour' in data:
            actions.append(f"{data['peak_hour']}시 피크 시간대 중심의 이벤트 및 할인을 운영합니다.")
        
        if 'top_zone' in data:
            actions.append(f"\"{data['top_zone']}\" 구역의 진열 및 상품 다양성을 강화합니다.")
        
        if 'attention_zone' in data:
            actions.append(f"\"{data['attention_zone']}\" 구역의 관심도를 활용한 연계 상품 및 번들 판매를 도입합니다.")
            actions.append(f"\"{data['attention_zone']}\" 구역의 체험 요소(시식, 테스트)를 확대합니다.")
        
        for action in actions:
            summary.append(f"  - {action}")
        
        summary.append("")
        
        # Conclusion
        summary.append("** Conclusion **")
        conclusion = (
            "  위 Action들을 실행할 경우, 주요 고객층의 만족도 향상과 피크 시간대 매출 증대가 "
            "기대됩니다. 또한 인기 구역의 상품 다양성 강화와 관심도 높은 구역의 체험 요소 확대를 통해 "
            "고객 체류 시간 증가 및 구매 전환율 개선에 기여할 수 있습니다. "
            "데이터 기반의 전략적 운영을 통해 매장 전체의 효율성과 수익성을 높일 수 있습니다."
        )
        summary.append(conclusion)
        
        return "\n".join(summary)
    
    def save_report(self, report: str, output_dir: str = None):
        """리포트를 파일로 저장"""
        import os
        
        # 출력 디렉토리 설정
        if output_dir is None:
            # 스크립트의 부모 디렉토리에서 reports 폴더 찾기
            script_dir = os.path.dirname(os.path.abspath(__file__))
            parent_dir = os.path.dirname(script_dir)
            output_dir = os.path.join(parent_dir, "reports")
        
        # 출력 디렉토리 생성
        os.makedirs(output_dir, exist_ok=True)
        
        # 파일명 생성
        filename = os.path.join(output_dir, f"oliveyoung_report_{ANALYSIS_DATE}.txt")
        
        # 파일 저장
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(report)
        
        print(f"\n[OK] 리포트가 '{filename}' 파일로 저장되었습니다.")
        return filename
    
    def close(self):
        """연결 종료"""
        if self.client:
            self.client.close()
            print("[OK] 데이터베이스 연결 종료")


def main():
    """메인 실행 함수"""
    print("\n" + "=" * 80)
    print("올리브영 성수 2F 매장 분석 시스템")
    print("=" * 80)
    
    analyzer = None
    
    try:
        # 분석기 초기화
        analyzer = OliveYoungAnalyzer()
        
        # 리포트 생성
        report = analyzer.generate_report()
        
        # 리포트 저장
        analyzer.save_report(report)
        
        print("\n[OK] 분석 완료!")
        
    except Exception as e:
        print(f"\n[ERROR] 오류 발생: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    finally:
        if analyzer:
            analyzer.close()


if __name__ == "__main__":
    main()
