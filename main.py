"""Start the local SAGE simulation dashboard."""
import argparse,os
from sage import __version__
from sage.server import create_server

def main():
 p=argparse.ArgumentParser(description="Run the SAGE smart-grid simulation")
 p.add_argument("--host",default=os.environ.get("SAGE_HOST","127.0.0.1"))
 p.add_argument("--port",type=int,default=int(os.environ.get("SAGE_PORT","8000")))
 a=p.parse_args(); server=create_server(a.host,a.port); host,port=server.server_address[:2]
 print(f"SAGE {__version__} simulation: http://{'localhost' if host=='0.0.0.0' else host}:{port}")
 print("Simulation only. No live assets or control systems are connected.")
 try: server.serve_forever(poll_interval=.5)
 except KeyboardInterrupt: print("\nStopping SAGE...")
 finally: server.server_close()
if __name__=="__main__": main()
