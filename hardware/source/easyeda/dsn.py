import pcbnew,sys,re
b=pcbnew.LoadBoard(sys.argv[1]);print(pcbnew.ExportSpecctraDSN(b,sys.argv[2]))
s=open(sys.argv[2]).read()
i=s.find('(network');print(s[s.find('(structure'):][:1800]);j=s.find('(class');print(s[j:][:1500]);print(s.count('(class'))
