import urllib.request,urllib.parse,xml.etree.ElementTree as ET,sys
prefix='Assets/Isaac/5.1/Isaac/People/DH_Characters/'+sys.argv[1]+'/'
url='https://omniverse-content-production.s3-us-west-2.amazonaws.com/?'+urllib.parse.urlencode({'list-type':'2','prefix':prefix})
root=ET.fromstring(urllib.request.urlopen(url,timeout=45).read())
ns={'s':'http://s3.amazonaws.com/doc/2006-03-01/'}
total=0
for e in root.findall('s:Contents',ns):
 k=e.find('s:Key',ns).text;z=int(e.find('s:Size',ns).text);total+=z
 print(round(z/1024/1024,2),k)
print('TOTAL MiB',round(total/1024/1024,2))
