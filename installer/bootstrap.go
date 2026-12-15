// Windows x64 bootstrap. No elevation, no PowerShell policy changes.
package main

import (
 "archive/zip"
 "bufio"
 "bytes"
 _ "embed"
 "fmt"
 "io"
 "os"
 "os/exec"
 "path/filepath"
 "strings"
 "time"
)

//go:embed payload.zip
var payload []byte
var input = bufio.NewReader(os.Stdin)

func ask(s string) bool { fmt.Print(s+" [s/N]: "); t,_:=input.ReadString('\n'); t=strings.ToLower(strings.TrimSpace(t)); return t=="s"||t=="si"||t=="sí" }
func unpack(dir string) error {
 z,e:=zip.NewReader(bytes.NewReader(payload),int64(len(payload)));if e!=nil{return e}
 for _,f:=range z.File {
  // Payload is bundled at build time; still reject paths, links and special files.
  n:=f.Name; if !filepath.IsLocal(filepath.FromSlash(n))||strings.ContainsAny(n,"\\:")||!f.Mode().IsRegular(){return fmt.Errorf("entrada no permitida: %s",n)}
  p:=filepath.Join(dir,filepath.FromSlash(n)); if e=os.MkdirAll(filepath.Dir(p),0700);e!=nil{return e}
  r,e:=f.Open();if e!=nil{return e}; w,e:=os.OpenFile(p,os.O_CREATE|os.O_EXCL|os.O_WRONLY,0600);if e!=nil{r.Close();return e}
  _,e=io.Copy(w,r); ce:=w.Close();r.Close();if e!=nil{return e};if ce!=nil{return ce}
 };return nil
}
func python() string {
 // Probe only interpreters which actually have Tk, venv and ensurepip.
 local:=os.Getenv("LOCALAPPDATA"); candidates:=[][]string{{filepath.Join(local,"Programs","Python","Python312","python.exe")},{"py.exe","-3.12"},{"py.exe","-3"},{"python.exe"}}
 for _,c:=range candidates {args:=append(append([]string{},c[1:]...),"-I","-c","import sys,tkinter,venv,ensurepip; assert sys.version_info >= (3,11); print(sys.executable)"); cmd:=exec.Command(c[0],args...);out,e:=cmd.Output(); if e==nil {p:=strings.TrimSpace(string(out));if filepath.IsAbs(p){return p}}};return ""
}
func run() error {
 uninstall:=len(os.Args)==2&&os.Args[1]=="--uninstall"; if len(os.Args)>1&&!uninstall{return fmt.Errorf("argumento no admitido")}
 fmt.Println("GAME-STUDIO-404 PRO | TEAM-404 3.2 ALPHA 2 | Instalador Windows x64")
 if uninstall {if !ask("Cierra GAME STUDIO 404 si esta abierto. Desinstalar el programa y sus accesos directos? Se conservan proyectos y recursos fuera del directorio de instalacion."){return nil}} else {if !ask("Cierra GAME STUDIO 404 si esta abierto. Instalar o actualizar para el usuario actual? Se descargaran dependencias de Python y Chromium si lo autorizas."){return nil}}
 p:=python();if p=="" {if uninstall{return fmt.Errorf("Python no disponible; consulta el manual de desinstalacion")}; if !ask("No se encontro Python compatible. Instalar Python 3.12 desde WinGet y aceptar los acuerdos del paquete y origen?"){return fmt.Errorf("Python necesario")}; c:=exec.Command("winget.exe","install","--id","Python.Python.3.12","--exact","--source","winget","--scope","user","--accept-package-agreements","--accept-source-agreements","--disable-interactivity");c.Stdout=os.Stdout;c.Stderr=os.Stderr;if e:=c.Run();e!=nil{return fmt.Errorf("WinGet: %w",e)};for i:=0;i<5&&p=="";i++ {p=python();if p==""{time.Sleep(time.Second)}};if p==""{return fmt.Errorf("Python instalado pero no detectable; vuelve a abrir el instalador")}}
 dir,e:=os.MkdirTemp("","gs404-setup-");if e!=nil{return e};defer os.RemoveAll(dir);if e=unpack(dir);e!=nil{return e}
 self,e:=os.Executable();if e!=nil{return e};args:=[]string{"-I","-X","utf8",filepath.Join(dir,"installer","windows_setup.py"),"--bootstrap",self};if uninstall{args=append(args,"--uninstall")}else{if !ask("Descargar Chromium para el laboratorio de pruebas? (No = instalar sin navegador)"){args=append(args,"--no-browser")}}
 c:=exec.Command(p,args...);c.Dir=dir;c.Stdout=os.Stdout;c.Stderr=os.Stderr;return c.Run()
}
func main(){code:=0;if e:=run();e!=nil{fmt.Fprintln(os.Stderr,"Instalacion/desinstalacion incompleta:",e);code=1};fmt.Print("Pulsa Intro para cerrar...");input.ReadString('\n');os.Exit(code)}
