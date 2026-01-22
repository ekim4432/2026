"""
Check available databases on ClickHouse server
"""

import clickhouse_connect

# ClickHouse connection settings
CLICKHOUSE_HOST = '192.168.49.157'
CLICKHOUSE_PORT = 8123
CLICKHOUSE_USER = 'elastic'
CLICKHOUSE_PASSWORD = 'R30LY9uRR0Vetp7w6Dzl'

try:
    # Connect without specifying database
    client = clickhouse_connect.get_client(
        host=CLICKHOUSE_HOST,
        port=CLICKHOUSE_PORT,
        username=CLICKHOUSE_USER,
        password=CLICKHOUSE_PASSWORD
    )
    
    print("Connected to ClickHouse server successfully!")
    print("\nAvailable databases:")
    print("-" * 50)
    
    # Query to get all databases
    result = client.query("SHOW DATABASES")
    
    for row in result.result_rows:
        db_name = row[0]
        print(f"  - {db_name}")
    
    print("\n" + "-" * 50)
    print(f"Total databases: {len(result.result_rows)}")
    
    client.close()
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
