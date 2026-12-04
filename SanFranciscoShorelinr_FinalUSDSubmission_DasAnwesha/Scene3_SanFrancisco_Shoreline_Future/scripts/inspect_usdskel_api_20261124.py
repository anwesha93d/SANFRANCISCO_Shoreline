import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import UsdSkel
print('CACHE',dir(UsdSkel.Cache));print('SKINNING QUERY',dir(UsdSkel.SkinningQuery));print('SKELETON QUERY',dir(UsdSkel.SkeletonQuery));print('SKINPOINTS DOC',UsdSkel.SkinningQuery.ComputeSkinnedPoints.__doc__)
