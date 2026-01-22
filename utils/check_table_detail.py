"""
line_in_out_individual 테이블의 전체 구조 확인
"""

import clickhouse_connect

CLICKHOUSE_HOST = '192.168.49.157'
CLICKHOUSE_PORT = 8123
CLICKHOUSE_USER = 'elastic'
CLICKHOUSE_PASSWORD = 'R30LY9uRR0Vetp7w6Dzl'
CLICKHOUSE_DB = 'bda_test'

client = clickhouse_connect.get_client(
    host=CLICKHOUSE_HOST,
    port=CLICKHOUSE_PORT,
    username=CLICKHOUSE_USER,
    password=CLICKHOUSE_PASSWORD,
    database=CLICKHOUSE_DB
)

try:
    # 테이블 구조 확인
    print("=" * 80)
    print("line_in_out_individual 테이블 전체 구조")
    print("=" * 80)
    
    query = "DESCRIBE TABLE line_in_out_individual"
    result = client.query(query)
    
    print(f"\n총 {len(result.result_rows)}개의 컬럼:\n")
    for row in result.result_rows:
        print(f"  {row[0]:<30} {row[1]}")
    
    # 샘플 데이터 확인
    print("\n" + "=" * 80)
    print("샘플 데이터 (최근 3건)")
    print("=" * 80)
    
    query = """
    SELECT *
    FROM line_in_out_individual
    ORDER BY date DESC
    LIMIT 3
    """
    result = client.query(query)
    
    columns = [col[0] for col in client.query("DESCRIBE TABLE line_in_out_individual").result_rows]
    
    for i, row in enumerate(result.result_rows, 1):
        print(f"\n[{i}번째 레코드]")
        for j, col in enumerate(columns):
            print(f"  {col:<30} {row[j]}")
    
    # 날짜 범위 확인
    print("\n" + "=" * 80)
    print("데이터 날짜 범위")
    print("=" * 80)
    
    query = """
    SELECT 
        min(date) as min_date,
        max(date) as max_date,
        count() as total_records
    FROM line_in_out_individual
    """
    result = client.query(query)
    
    if result.result_rows:
        min_date, max_date, total = result.result_rows[0]
        print(f"\n최소 날짜: {min_date}")
        print(f"최대 날짜: {max_date}")
        print(f"총 레코드: {total:,}")
    
    # 2025-01-01 데이터 확인
    print("\n" + "=" * 80)
    print("2025-01-01 데이터 확인")
    print("=" * 80)
    
    query = """
    SELECT *
    FROM line_in_out_individual
    WHERE date = '2025-01-01'
    LIMIT 5
    """
    result = client.query(query)
    
    print(f"\n2025-01-01 데이터 건수: {len(result.result_rows)}")
    
    if result.result_rows:
        print("\n샘플 데이터:")
        for i, row in enumerate(result.result_rows, 1):
            print(f"\n[{i}번째 레코드]")
            for j, col in enumerate(columns):
                print(f"  {col:<30} {row[j]}")

except Exception as e:
    print(f"\n오류 발생: {e}")
    import traceback
    traceback.print_exc()

finally:
    client.close()
