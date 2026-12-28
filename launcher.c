#include <windows.h>
#include <wchar.h>
#include <stdio.h>
int wmain(void){
    wchar_t dir[32768],exe[32768],args[32768];
    DWORD n=GetModuleFileNameW(NULL,dir,32768);
    if(!n||n>32000)return 1;
    *wcsrchr(dir,L'\\')=0;
    SetCurrentDirectoryW(dir);
    swprintf(exe,32768,L"%ls\\runtime\\python.exe",dir);
    swprintf(args,32768,L"\"%ls\" server.py",exe);
    STARTUPINFOW si={0};si.cb=sizeof(si);
    PROCESS_INFORMATION pi={0};
    DWORD code=1;
    if(CreateProcessW(exe,args,NULL,NULL,FALSE,0,NULL,dir,&si,&pi)){
        WaitForSingleObject(pi.hProcess,INFINITE);
        GetExitCodeProcess(pi.hProcess,&code);
        CloseHandle(pi.hThread);CloseHandle(pi.hProcess);
    }
    if(code){puts("Panel acilamadi. ZIP dosyasini tamamen cikarin ve varsa eski paneli kapatin. Enter ile kapat.");getchar();}
    return code;
}
