// Supported Shell view APIs only. No ListView messages, remote memory, or file operations.
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public static class HuskyShellLayout {
 [StructLayout(LayoutKind.Sequential)] public struct Point {public int X,Y; public Point(int x,int y){X=x;Y=y;}}
 [ComImport,Guid("6D5140C1-7436-11CE-8034-00AA006009FA"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
 interface ServiceProvider {[PreserveSig]int QueryService(ref Guid service,ref Guid iid,out IntPtr value);}
 [ComImport,Guid("000214E2-0000-0000-C000-000000000046"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
 interface Browser {
  void GetWindow(out IntPtr h);void ContextSensitiveHelp(bool b);
  void InsertMenus(IntPtr a,IntPtr b);void SetMenu(IntPtr a,IntPtr b,IntPtr c);void RemoveMenus(IntPtr a);
  void SetStatusText(IntPtr a);void EnableModeless(bool b);void TranslateAccelerator(IntPtr a,ushort b);
  void BrowseObject(IntPtr a,uint b);void GetViewStateStream(uint a,out IntPtr b);void GetControlWindow(uint a,out IntPtr b);
  void SendControlMsg(uint a,uint b,IntPtr c,IntPtr d,out IntPtr e);void QueryActiveShellView(out IntPtr view);
 }
 [ComImport,Guid("cde725b0-ccc9-4519-917e-325d72fab4ce"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
 interface FolderView {
  void GetCurrentViewMode(out uint mode);void SetCurrentViewMode(uint mode);void GetFolder(ref Guid iid,out IntPtr folder);
  void Item(int index,out IntPtr pidl);void ItemCount(uint flags,out int count);void Items(uint flags,ref Guid iid,out IntPtr items);
  void GetSelectionMarkedItem(out int item);void GetFocusedItem(out int item);void GetItemPosition(IntPtr pidl,out Point point);
  void GetSpacing(out Point p);void GetDefaultSpacing(out Point p);[PreserveSig]int GetAutoArrange();
  void SelectItem(int item,uint flags);
  void SelectAndPositionItems(uint count,[MarshalAs(UnmanagedType.LPArray,SizeParamIndex=0)] IntPtr[] pidls,
   [MarshalAs(UnmanagedType.LPArray,SizeParamIndex=0)] Point[] points,uint flags);
 }
 [DllImport("shell32.dll")]static extern uint ILGetSize(IntPtr pidl);
 [DllImport("shell32.dll")]static extern int SHGetNameFromIDList(IntPtr pidl,uint kind,out IntPtr name);
 [StructLayout(LayoutKind.Sequential,CharSet=CharSet.Unicode)] struct IconInfo {public IntPtr icon;public int index;public uint attributes;[MarshalAs(UnmanagedType.ByValTStr,SizeConst=260)]public string name;[MarshalAs(UnmanagedType.ByValTStr,SizeConst=80)]public string type;}
 [DllImport("shell32.dll",CharSet=CharSet.Unicode)]static extern IntPtr SHGetFileInfo(IntPtr pidl,uint a,out IconInfo info,uint size,uint flags);
 [DllImport("user32.dll")]static extern bool DestroyIcon(IntPtr icon);
 static string Bitmap(IntPtr pidl){IconInfo info;if(SHGetFileInfo(pidl,0,out info,(uint)Marshal.SizeOf(typeof(IconInfo)),0x108)==IntPtr.Zero)return "";
  try{using(var icon=System.Drawing.Icon.FromHandle(info.icon))using(var bitmap=icon.ToBitmap())using(var stream=new System.IO.MemoryStream()){bitmap.Save(stream,System.Drawing.Imaging.ImageFormat.Png);return Convert.ToBase64String(stream.ToArray());}}
  finally{DestroyIcon(info.icon);}}
 public class Item {public string id,kind,image;public int x,y;public bool protectedItem,selected;}
 public class Snapshot {public Item[] items;public int spacingX,spacingY;public bool autoArrange;public long view;}
 static FolderView View(out long handle) {
  Type type=Type.GetTypeFromCLSID(new Guid("9BA05972-F6A8-11CF-A442-00A0C90A8F39"));
  dynamic windows=Activator.CreateInstance(type);object location=0,root=0;int hwnd=0;
  object desktop=windows.FindWindowSW(ref location,ref root,8,out hwnd,1);
  if(desktop==null)throw new InvalidOperationException("Desktop Shell view unavailable");
  Guid service=new Guid("4C96BE40-915C-11CF-99D3-00AA004AE837"),iid=new Guid("000214E2-0000-0000-C000-000000000046");
  IntPtr browser;Marshal.ThrowExceptionForHR(((ServiceProvider)desktop).QueryService(ref service,ref iid,out browser));
  try {
   Browser b=(Browser)Marshal.GetObjectForIUnknown(browser);IntPtr view;b.QueryActiveShellView(out view);
   try {handle=hwnd;return (FolderView)Marshal.GetObjectForIUnknown(view);}finally{Marshal.Release(view);}
  }finally{Marshal.Release(browser);}
 }
 static string Identity(IntPtr pidl){uint size=ILGetSize(pidl);if(size<2||size>65536)throw new InvalidOperationException("Invalid Shell identity");byte[] bytes=new byte[size];Marshal.Copy(pidl,bytes,0,(int)size);return Convert.ToBase64String(bytes);}
 public static Snapshot Read(){long handle;FolderView view=View(out handle);int count;view.ItemCount(2,out count);
  if(count>512)throw new InvalidOperationException("Desktop exceeds bounded item limit");
  var items=new List<Item>();Point spacing;view.GetSpacing(out spacing);int selected=-1;try{view.GetSelectionMarkedItem(out selected);}catch{}
  for(int i=0;i<count;i++){IntPtr pidl;view.Item(i,out pidl);try{Point p;view.GetItemPosition(pidl,out p);
   string kind="system";bool protect=true;IntPtr name;
   if(SHGetNameFromIDList(pidl,0x80058000,out name)==0){try{string path=Marshal.PtrToStringUni(name);string ext=System.IO.Path.GetExtension(path).ToLowerInvariant();
    kind=(ext==".lnk"||ext==".url"||ext==".exe")?"application":ext==""?"folder":"document";protect=false;}finally{Marshal.FreeCoTaskMem(name);}}
   items.Add(new Item{id=Identity(pidl),kind=kind,image=Bitmap(pidl),x=p.X,y=p.Y,protectedItem=protect,selected=i==selected});
  }finally{Marshal.FreeCoTaskMem(pidl);}}
  return new Snapshot{items=items.ToArray(),spacingX=spacing.X,spacingY=spacing.Y,autoArrange=view.GetAutoArrange()==0,view=handle};
 }
 public static void Position(string id,int oldX,int oldY,int x,int y){long h;FolderView view=View(out h);
  if(view.GetAutoArrange()!=1)throw new InvalidOperationException("Auto arrange enabled or unknown");
  int count;view.ItemCount(2,out count);
  for(int i=0;i<count;i++){IntPtr pidl;view.Item(i,out pidl);try{if(Identity(pidl)!=id)continue;Point p;view.GetItemPosition(pidl,out p);
   if(p.X!=oldX||p.Y!=oldY)throw new InvalidOperationException("External layout change");
   view.SelectAndPositionItems(1,new[]{pidl},new[]{new Point(x,y)},0x80);view.GetItemPosition(pidl,out p);
   if(p.X!=x||p.Y!=y)throw new InvalidOperationException("Shell position verification failed");return;
  }finally{Marshal.FreeCoTaskMem(pidl);}}
  throw new InvalidOperationException("Stale Shell identity");
 }
}
