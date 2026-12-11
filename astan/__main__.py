"""Run the independent Astan Flask application."""
import argparse
from waitress import serve
from . import create_app

def main():
    parser=argparse.ArgumentParser(description='Astan architecture studio')
    parser.add_argument('--port',type=int,default=8030)
    parser.add_argument('--host',default='127.0.0.1')
    args=parser.parse_args()
    print(f'Astan: http://{args.host}:{args.port}/',flush=True)
    print(f'Admin: http://{args.host}:{args.port}/admin/',flush=True)
    serve(create_app(),host=args.host,port=args.port,threads=4)

if __name__=='__main__': main()
