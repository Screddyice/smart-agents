"""Smart Agents operator commands. No command is run during package installation."""
import argparse
import json
import os
from pathlib import Path


def check_search():
    """One bounded read through the configured adapter. Never emit its payload."""
    import asyncio
    import logging
    import re
    import httpx
    from .mcp import NO_LESSONS, search
    from .userconfig import load

    # FastMCP configures INFO logging in a fresh process. HTTPX logs the
    # entire endpoint to stderr at that level, even for successful calls.
    http_log = logging.getLogger('httpx')
    previous = http_log.disabled
    http_log.disabled = True
    try:
        load()
        result = asyncio.run(search('Verify a deployment with a rollback plan', limit=1))
        if result == NO_LESSONS:
            status = 'empty'
        elif re.match(r'^#\S+ \[[^\n]*\]\n\s*\S', result):
            status = 'result'
        else:
            status = 'invalid_response'
    except httpx.HTTPStatusError as error:
        status = f'http_{error.response.status_code}'
    except httpx.TimeoutException:
        status = 'timeout'
    except httpx.RequestError:
        status = 'transport_error'
    except Exception:
        # Exception messages can contain URLs, config lines and response fragments.
        status = 'error'
    finally:
        http_log.disabled = previous
    route = 'gateway' if os.environ.get('CORPUS_GATEWAY_URL') else 'direct'
    print(json.dumps({'route': route, 'status': status, 'result_returned': status == 'result'}))
    return 0 if status == 'result' else 1


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    weekly=sub.add_parser('weekly',help='prepare or explicitly train the local cross-encoder')
    weekly.add_argument('--triples',type=Path,default=os.environ.get('SMART_AGENTS_TRIPLES'))
    weekly.add_argument('--state',type=Path,default=Path(os.environ.get('SMART_AGENTS_STATE_DIR',Path.home()/'.local/state/smart-agents')))
    weekly.add_argument('--dry-run',action='store_true')
    weekly.add_argument('--build-count',type=int,default=0,help='explicitly prepare this many new labeled examples before training')
    weekly.add_argument('--base',default='cross-encoder/ms-marco-MiniLM-L-6-v2')
    for name in ('record','feedback','review-feedback'):
        command=sub.add_parser(name,help='explicit trusted administrative write from a JSON file')
        command.add_argument('file',type=Path)
    sub.add_parser('mcp',help='serve the read-only MCP over stdio')
    sub.add_parser('check-search',help='run one read-only search and print only sanitized status')
    sub.add_parser('coverage',help='show capture boundaries')
    args=parser.parse_args()
    if args.command=='weekly':
        if not args.triples:parser.error('--triples or SMART_AGENTS_TRIPLES is required')
        if args.build_count:
            if args.dry_run:parser.error('Dry run does not call external labelers; build examples separately')
            if not 1<=args.build_count<=1000:parser.error('build-count must be between 1 and 1000')
            import subprocess,sys
            subprocess.run([sys.executable,'-m','smart_agents.rerank.triples','--n',str(args.build_count),'--out',str(args.triples)],check=True)
        from .weekly import run
        print(run(triples=args.triples,state=args.state,dry_run=args.dry_run,base=args.base))
    elif args.command in ('record','feedback','review-feedback'):
        from .admin import post
        value=json.loads(args.file.read_text())
        if args.command=='feedback':
            from .feedback import Feedback
            value=Feedback.model_validate(value).model_dump()
        if args.command=='review-feedback':
            from .feedback import FeedbackReview
            feedback_id=value.pop('feedback_id')
            if type(feedback_id) is not int or feedback_id<1:parser.error('Invalid feedback_id')
            value=FeedbackReview.model_validate(value).model_dump()
            path=f'/feedback/{feedback_id}/review'
        else:path='/corrections' if args.command=='record' else '/feedback'
        print(json.dumps(post(path,value)))
    elif args.command=='check-search':
        raise SystemExit(check_search())
    elif args.command=='mcp':
        from .mcp import main as serve
        serve()
    else:
        print('cmem: distilled observations and summaries only; raw prompts excluded.\nExplicit record: trusted correction/discovery evidence.\nOther hosts: capture is verified per profile/source; MCP availability alone does not prove capture.')


if __name__=='__main__':main()
