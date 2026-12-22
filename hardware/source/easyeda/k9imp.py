import pcbnew as K
print(K.GetBuildVersion())
b=K.PCB_IO_MGR.Load(K.PCB_IO_MGR.EASYEDA,'/root/w/eda/pcb.json')
print('fp',len(b.GetFootprints()),'tracks',len(b.GetTracks()),'zones',len(b.Zones()),'nets',b.GetNetCount())
b.BuildConnectivity();print('unconnected',b.GetConnectivity().GetUnconnectedCount(False))
K.SaveBoard('/root/w/eda/imp.kicad_pcb',b)
