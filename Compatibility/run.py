import concurrent.futures, hashlib, json, os, pathlib, subprocess, tempfile
P = pathlib.Path
lab = P(__file__).resolve().parent
import argparse, shutil
parser = argparse.ArgumentParser(description="Scan local 7z cartridge archives")
parser.add_argument("folder",type=P)
source = parser.parse_args().folder.resolve()
if not source.is_dir() or not any(source.glob("*.7z")):
    parser.error("Choose a directory containing .7z archives")
seven = shutil.which('7z') or P(os.environ.get('ProgramFiles', 'C:/Program Files')) / '7-Zip/7z.exe'

def run():
    with tempfile.TemporaryDirectory(prefix='snes-compat-') as temp:
        temp = P(temp)
        index, aliases = {}, {}
        for archive in sorted(source.glob('*.7z')):
            folder = temp / archive.stem
            subprocess.run([seven, 'x', '-y', '-bso0', '-bsp0', '-r', f'-o{folder}', archive, '*.sfc', '*.smc', '*.bs', '*.st'], check=True)
            for file in sorted(folder.rglob('*')):
                if not file.is_file() or file.suffix.lower() not in {'.smc','.sfc','.bs','.st'}:
                    continue
                key = hashlib.sha256(file.read_bytes()).hexdigest()
                aliases.setdefault(key, []).append(file.relative_to(temp).as_posix())
                index.setdefault(key, file)
        print(f'{sum(map(len, aliases.values()))} entries, {len(index)} unique', flush=True)
        def batch(keys):
            with tempfile.NamedTemporaryFile(dir=temp, suffix='.json', delete=False) as manifest:
                manifest.write(json.dumps([str(index[k]) for k in keys]).encode())
            try:
                p = subprocess.run(['node', lab/'worker.cjs', manifest.name], capture_output=True, encoding='utf8', timeout=180)
                rows = {r['file']: r for line in p.stdout.splitlines() if line.startswith('{') for r in [json.loads(line)]}
                return [{**rows.get(str(index[k]), {'status':'worker stopped', 'error':p.stderr[-500:]}), 'file':aliases[k][0], 'sha256':k, 'aliases':aliases[k]} for k in keys]
            except subprocess.TimeoutExpired:
                if len(keys)==1:
                    return [{'file':aliases[keys[0]][0], 'sha256':keys[0], 'aliases':aliases[keys[0]], 'status':'timeout'}]
                return batch(keys[:len(keys)//2])+batch(keys[len(keys)//2:])
            finally:
                P(manifest.name).unlink()
        keys = list(index)
        if not keys: raise SystemExit('No supported images')
        with (lab/'pending.jsonl').open('w',encoding='utf8') as output, concurrent.futures.ThreadPoolExecutor(max_workers=min(8,os.cpu_count() or 4)) as executor:
            jobs = [executor.submit(batch,keys[i:i+12]) for i in range(0,len(keys),12)]
            count = 0
            for job in concurrent.futures.as_completed(jobs):
                for row in job.result():
                    output.write(json.dumps(row)+'\n')
                    count += 1
                output.flush()
                if count%120<12: print(count,flush=True)
        (lab/'pending.jsonl').replace(lab/'results.jsonl')
if __name__=='__main__':
    run()
