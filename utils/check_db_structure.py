"""
ClickHouse 데이터베이스 테이블 구조 확인 스크립트
"""

import clickhouse_connect

# ClickHouse 연결 설정
CLICKHOUSE_HOST = '192.168.49.157'
CLICKHOUSE_PORT = 8123
CLICKHOUSE_USER = 'elastic'
CLICKHOUSE_PASSWORD = 'R30LY9uRR0Vetp7w6Dzl'
CLICKHOUSE_DB = 'bda_test'

def check_database_structure():
    """데이터베이스 구조 확인"""
    client = clickhouse_connect.get_client(
        host=CLICKHOUSE_HOST,
        port=CLICKHOUSE_PORT,
        username=CLICKHOUSE_USER,
        password=CLICKHOUSE_PASSWORD,
        database=CLICKHOUSE_DB
    )
    
    try:
        # 1. 데이터베이스의 모든 테이블 조회
        print("=" * 80)
        print("데이터베이스 테이블 목록")
        print("=" * 80)
        
        query = "SHOW TABLES"
        result = client.query(query)
        
        tables = [row[0] for row in result.result_rows]
        print(f"\n총 {len(tables)}개의 테이블이 있습니다:\n")
        for table in sorted(tables):
            print(f"  - {table}")
        
        # 2. 주요 테이블 구조 확인
        key_tables = ['line_in_out_individual', 'detected_time', 'zone', 
                      'zone_in_out_individual', 'stay', 'zone_dwell_range']
        
        print("\n" + "=" * 80)
        print("주요 테이블 구조 확인")
        print("=" * 80)
        
        for table in key_tables:
            if table in tables:
                print(f"\n[{table}] 테이블 구조:")
                query = f"DESCRIBE TABLE {table}"
                result = client.query(query)
                
                for row in result.result_rows[:10]:  # 처음 10개 컬럼만 표시
                    print(f"  {row[0]}: {row[1]}")
                
                if len(result.result_rows) > 10:
                    print(f"  ... (총 {len(result.result_rows)}개 컬럼)")
                
                # 데이터 개수 확인
                count_query = f"SELECT count() FROM {table}"
                count_result = client.query(count_query)
                print(f"  → 총 레코드 수: {count_result.result_rows[0][0]:,}")
            else:
                print(f"\n[{table}] 테이블이 존재하지 않습니다.")
        
        # 3. line_in_out_individual 테이블의 샘플 데이터 확인
        if 'line_in_out_individual' in tables:
            print("\n" + "=" * 80)
            print("line_in_out_individual 샘플 데이터 (최근 5건)")
            print("=" * 80)
            
            query = """
            SELECT *
            FROM line_in_out_individual
            ORDER BY date DESC, time DESC
            LIMIT 5
            """
            result = client.query(query)
            
            if result.result_rows:
                # 컬럼명 출력
                columns = [col[0] for col in client.query("DESCRIBE TABLE line_in_out_individual").result_rows]
                print("\n컬럼:", ", ".join(columns[:10]))
                
                for i, row in enumerate(result.result_rows, 1):
                    print(f"\n{i}번째 레코드:")
                    for j, col in enumerate(columns[:10]):
                        print(f"  {col}: {row[j]}")
        
        # 4. 날짜별 데이터 분포 확인
        if 'line_in_out_individual' in tables:
            print("\n" + "=" * 80)
            print("날짜별 데이터 분포")
            print("=" * 80)
            
            query = """
            SELECT 
                date,
                count() as record_count,
                uniqExact(person_seq) as unique_visitors
            FROM line_in_out_individual
            WHERE date >= '2025-01-01' AND date <= '2025-01-31'
            GROUP BY date
            ORDER BY date DESC
            LIMIT 10
            """
            result = client.query(query)
            
            print("\n날짜\t\t레코드 수\t고유 방문객")
            print("-" * 60)
            for row in result.result_rows:
                print(f"{row[0]}\t{row[1]:,}\t\t{row[2]:,}")
        
    except Exception as e:
        print(f"\n오류 발생: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        client.close()

if __name__ == "__main__":
    check_database_structure()
