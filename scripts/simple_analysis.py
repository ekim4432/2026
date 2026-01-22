"""
올리브영 성수 2F 매장 간단 분석 리포트 생성 스크립트
실제 데이터베이스 스키마에 맞춰 작성됨

데이터베이스 정보:
- 테이블: line_in_out_individual (date, p_cnt)
- 데이터 범위: 2024-08-06 ~ 2024-08-31
"""

import clickhouse_connect
from datetime import datetime, timedelta
import pandas as pd
from typing import Dict, Any

# ClickHouse 연결 설정
CLICKHOUSE_HOST = '192.168.49.157'
CLICKHOUSE_PORT = 8123
CLICKHOUSE_USER = 'elastic'
CLICKHOUSE_PASSWORD = 'R30LY9uRR0Vetp7w6Dzl'
CLICKHOUSE_DB = 'bda_test'

# 분석 기준일 (실제 데이터가 있는 날짜로 변경)
ANALYSIS_DATE = '2024-08-31'  # 데이터가 있는 최신 날짜


class SimpleOliveYoungAnalyzer:
    def __init__(self):
        """ClickHouse 클라이언트 초기화"""
        self.client = clickhouse_connect.get_client(
            host=CLICKHOUSE_HOST,
            port=CLICKHOUSE_PORT,
            username=CLICKHOUSE_USER,
            password=CLICKHOUSE_PASSWORD,
            database=CLICKHOUSE_DB
        )
        
    def get_visitor_stats(self) -> Dict[str, Any]:
        """방문객수 분석 (간단 버전)"""
        query = f"""
        WITH
        today_data AS (
            SELECT
                date,
                sum(p_cnt) AS visitors
            FROM line_in_out_individual
            WHERE date = '{ANALYSIS_DATE}'
            GROUP BY date
        ),
        last_week_data AS (
            SELECT
                date,
                sum(p_cnt) AS visitors
            FROM line_in_out_individual
            WHERE date = toDate('{ANALYSIS_DATE}') - 7
            GROUP BY date
        )
        SELECT
            (SELECT visitors FROM today_data) AS visitors_today,
            (SELECT visitors FROM last_week_data) AS visitors_last_week
        """
        
        result = self.client.query(query)
        if result.result_rows and result.result_rows[0]:
            visitors_today, visitors_last_week = result.result_rows[0]
            
            # None 처리
            visitors_today = visitors_today or 0
            visitors_last_week = visitors_last_week or 0
            
            diff = visitors_today - visitors_last_week
            change_pct = (diff * 100.0 / visitors_last_week) if visitors_last_week > 0 else 0
            
            return {
                'visitors_today': visitors_today,
                'visitors_last_week': visitors_last_week,
                'diff': diff,
                'change_pct': change_pct
            }
        return None
    
    def get_weekly_trend(self) -> list:
        """주간 트렌드 분석"""
        query = f"""
        SELECT
            date,
            sum(p_cnt) AS visitors
        FROM line_in_out_individual
        WHERE date >= toDate('{ANALYSIS_DATE}') - 7
          AND date <= '{ANALYSIS_DATE}'
        GROUP BY date
        ORDER BY date
        """
        
        result = self.client.query(query)
        return result.result_rows if result.result_rows else []
    
    def get_all_data_summary(self) -> Dict[str, Any]:
        """전체 데이터 요약"""
        query = """
        SELECT
            min(date) AS min_date,
            max(date) AS max_date,
            count(DISTINCT date) AS total_days,
            sum(p_cnt) AS total_visitors,
            avg(p_cnt) AS avg_visitors_per_record,
            max(p_cnt) AS max_visitors
        FROM line_in_out_individual
        """
        
        result = self.client.query(query)
        if result.result_rows:
            row = result.result_rows[0]
            return {
                'min_date': row[0],
                'max_date': row[1],
                'total_days': row[2],
                'total_visitors': row[3],
                'avg_visitors': row[4],
                'max_visitors': row[5]
            }
        return None
    
    def generate_report(self) -> str:
        """전체 리포트 생성"""
        print("=" * 80)
        print(f"올리브영 성수 2F 매장 분석 리포트 (간단 버전)")
        print(f"분석 기준일: {ANALYSIS_DATE}")
        print("=" * 80)
        print()
        
        report = []
        report.append("=" * 80)
        report.append(f"올리브영 성수 2F 매장 분석 리포트 (간단 버전)")
        report.append(f"분석 기준일: {ANALYSIS_DATE}")
        report.append("=" * 80)
        report.append("")
        
        # 데이터 범위 정보
        print("\n[데이터 정보]")
        report.append("[데이터 정보]")
        report.append("")
        
        summary = self.get_all_data_summary()
        if summary:
            message = (f"데이터 기간: {summary['min_date']} ~ {summary['max_date']} "
                      f"(총 {summary['total_days']}일)\n"
                      f"총 방문객 수: {summary['total_visitors']:,}명\n"
                      f"일평균 방문객: {summary['avg_visitors']:.0f}명\n"
                      f"최대 방문객: {summary['max_visitors']:,}명")
            
            print(f"  {message}")
            report.append(f"  {message}")
            report.append("")
        
        # 방문객 분석
        print("\n[1. 방문객 분석]")
        report.append("[1. 방문객 분석]")
        report.append("")
        
        visitor_stats = self.get_visitor_stats()
        if visitor_stats:
            visitors_today = visitor_stats['visitors_today']
            visitors_last_week = visitor_stats['visitors_last_week']
            diff = visitor_stats['diff']
            change_pct = visitor_stats['change_pct']
            
            if visitors_last_week > 0:
                message = (f"{ANALYSIS_DATE} 방문객은 {visitors_today:,}명이며, "
                          f"전주 동일 요일({visitors_last_week:,}명) 대비 {abs(diff):,}명 "
                          f"{'증가' if diff > 0 else '감소'}하여 {abs(change_pct):.1f}% "
                          f"{'상승' if change_pct > 0 else '하락'}했습니다.")
            else:
                message = (f"{ANALYSIS_DATE} 방문객은 {visitors_today:,}명입니다. "
                          f"(전주 동일 요일 데이터 없음)")
            
            print(f"  {message}")
            report.append(f"  {message}")
            report.append("")
        
        # 주간 트렌드
        print("\n[2. 주간 트렌드]")
        report.append("[2. 주간 트렌드]")
        report.append("")
        
        weekly_data = self.get_weekly_trend()
        if weekly_data:
            print("  날짜별 방문객 수:")
            report.append("  날짜별 방문객 수:")
            
            for date, visitors in weekly_data:
                line = f"    {date}: {visitors:,}명"
                print(line)
                report.append(line)
            
            report.append("")
            
            # 평균 계산
            avg_visitors = sum(v for _, v in weekly_data) / len(weekly_data)
            message = f"  주간 평균: {avg_visitors:.0f}명"
            print(f"\n{message}")
            report.append(message)
            report.append("")
        
        print("\n" + "=" * 80)
        print("리포트 생성 완료")
        print("=" * 80)
        
        report.append("=" * 80)
        report.append("리포트 생성 완료")
        report.append("=" * 80)
        report.append("")
        report.append("※ 주의: 현재 데이터베이스에는 line_in_out_individual 테이블만 존재하며,")
        report.append("   date와 p_cnt 컬럼만 사용 가능합니다.")
        report.append("   요청하신 상세 분석(성별/연령대별, 구역별 등)을 위해서는")
        report.append("   추가 테이블(detected_time, zone, stay 등)이 필요합니다.")
        
        return "\n".join(report)
    
    def save_report(self, report: str, filename: str = "simple_analysis_report.txt"):
        """리포트를 파일로 저장"""
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"\n리포트가 '{filename}' 파일로 저장되었습니다.")
    
    def close(self):
        """연결 종료"""
        self.client.close()


def main():
    """메인 실행 함수"""
    analyzer = SimpleOliveYoungAnalyzer()
    
    try:
        # 리포트 생성
        report = analyzer.generate_report()
        
        # 리포트 저장
        analyzer.save_report(report, f"oliveyoung_simple_report_{ANALYSIS_DATE}.txt")
        
    except Exception as e:
        print(f"오류 발생: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        analyzer.close()


if __name__ == "__main__":
    main()
