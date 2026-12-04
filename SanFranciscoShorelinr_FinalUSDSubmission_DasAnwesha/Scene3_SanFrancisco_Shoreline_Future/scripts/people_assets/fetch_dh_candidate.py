import pathlib,urllib.request,sys
key=sys.argv[1]
path=pathlib.Path('people_assets/isaac/DH_Characters')/key
path.mkdir(parents=True,exist_ok=True)
url='https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/5.1/Isaac/People/DH_Characters/'+key+'/'+key+'.usd'
out=path/(key+'.usd')
if not out.exists():
 with urllib.request.urlopen(url,timeout=90) as response, out.open('wb') as f:
  while True:
   data=response.read(1024*1024)
   if not data:break
   f.write(data)
print(out, out.stat().st_size)
