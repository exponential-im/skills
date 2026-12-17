"""Read a ticket's tags through tRPC `tag.listForEntity`.

`exponential tickets list` returns no tags, and `tickets list --label` fails on
large backlogs, so read the tags one ticket at a time. Auth: EXPONENTIAL_TOKEN
(and EXPONENTIAL_API_URL), else the CLI's config file under $HOME.
"""
import glob, json, os, sys, urllib.parse, urllib.request


def cli_config():
    if os.environ.get('EXPONENTIAL_TOKEN'):
        return os.environ.get('EXPONENTIAL_API_URL', 'https://www.exponential.im').rstrip('/'), os.environ['EXPONENTIAL_TOKEN']
    home = os.path.expanduser('~')
    for path in glob.glob(f'{home}/Library/Preferences/exponential-cli-nodejs/config.json') + \
            glob.glob(f'{home}/.config/exponential-cli-nodejs/config.json'):
        c = json.load(open(path))
        return c['apiUrl'].rstrip('/'), c['token']
    sys.exit('no exponential CLI config under $HOME; run `exponential auth login` or set EXPONENTIAL_TOKEN')


API, TOKEN = cli_config()


def tags_for(ticket_id):
    """[{id, name}] for one ticket. Retries twice, then exits."""
    q = urllib.parse.quote(json.dumps({'json': {'entityType': 'ticket', 'entityId': ticket_id}}))
    req = urllib.request.Request(f'{API}/api/trpc/tag.listForEntity?input={q}',
                                 headers={'Authorization': f'Bearer {TOKEN}'})
    err = None
    for _ in range(3):
        try:
            data = json.load(urllib.request.urlopen(req, timeout=30))
            return [{'id': t['id'], 'name': t['name']} for t in data['result']['data']['json']]
        except Exception as e:
            err = e
    sys.exit(f'tag.listForEntity failed for {ticket_id}: {err}')


if __name__ == '__main__':
    for tid in sys.argv[1:]:
        print(tid, json.dumps([t['name'] for t in tags_for(tid)]))
