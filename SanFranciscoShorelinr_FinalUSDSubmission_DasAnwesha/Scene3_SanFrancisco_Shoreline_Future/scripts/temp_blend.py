exec(open('test_speed_up_waterfront_guarded.py').read().split("r=s.GetRootLayer()")[0])
a=s.GetAttributeAtPath('/Person_Promenade_Test/Character/party_m_0001/ManRoot/Party_M_0001/Party_M_0001/Party_M_0001/Animation.blendShapeWeights')
print(a.GetTimeSamples()); print('firstlast',a.Get(a.GetTimeSamples()[0]),a.Get(a.GetTimeSamples()[-1]));print('stack',a.GetPropertyStack())
