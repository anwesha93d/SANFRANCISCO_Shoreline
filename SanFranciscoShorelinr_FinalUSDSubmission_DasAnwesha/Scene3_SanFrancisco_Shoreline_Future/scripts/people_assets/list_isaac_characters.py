import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

import sys
prefix='Assets/Isaac/5.1/Isaac/People/' + (sys.argv[1] if len(sys.argv)>1 else 'Characters') + '/'
base='https://omniverse-content-production.s3-us-west-2.amazonaws.com/'
url=base+'?'+urllib.parse.urlencode({'list-type':'2','prefix':prefix,'delimiter':'/'})
root=ET.fromstring(urllib.request.urlopen(url,timeout=45).read())
ns={'s':'http://s3.amazonaws.com/doc/2006-03-01/'}
for e in root.findall('s:CommonPrefixes/s:Prefix',ns): print(e.text)
for e in root.findall('s:Contents',ns):
 print(e.find('s:Key',ns).text, e.find('s:Size',ns).text)
