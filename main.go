package main

import (
	"bufio"
	"crypto/sha256"
	"embed"
	"fmt"
	"io"
	"io/fs"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"
)

//go:embed app/demo.mp4 app/cinematic app/localflows all:app/ffkit app/coffee.png app/*.py app/*.html app/*.lock app/LICENSE.txt app/README.md app/instagram
var files embed.FS
var root string
var output io.Writer = os.Stdout

func say(s string) { fmt.Fprintln(output, s) }
func check(e error) {
	if e != nil {
		panic(e)
	}
}
func run(name string, args ...string) {
	c := exec.Command(name, args...)
	c.Stdout = output
	c.Stderr = output
	c.Stdin = os.Stdin
	check(c.Run())
}
func fetchPython(dst string) {
	const digest = "9db919cefe30a0051658c600a9912acb0cd2b872aaf35842c9ec2bf401efa848"
	say("Downloading Python 3.14.2 from python.org ...")
	client := http.Client{Timeout: 12 * time.Minute}
	r, e := client.Get("https://www.python.org/ftp/python/3.14.2/python-3.14.2-amd64.exe")
	check(e)
	defer r.Body.Close()
	if r.StatusCode != 200 {
		panic(r.Status)
	}
	f, e := os.Create(dst)
	check(e)
	h := sha256.New()
	_, e = io.Copy(io.MultiWriter(f, h), r.Body)
	ce := f.Close()
	check(e)
	check(ce)
	if fmt.Sprintf("%x", h.Sum(nil)) != digest {
		os.Remove(dst)
		panic("Python installer verification failed")
	}
}
func findPython() string {
	base := filepath.Join(os.Getenv("LOCALAPPDATA"), "Programs", "Python", "Python314", "python.exe")
	for _, cmd := range [][]string{{base}, {"py.exe", "-3.14"}, {"python.exe"}} {
		exe, e := exec.LookPath(cmd[0])
		if e != nil || strings.Contains(strings.ToLower(exe), "\\windowsapps\\") {
			continue
		}
		args := append(cmd[1:], "-I", "-X", "utf8", "-c", "import sys,sysconfig,venv,ensurepip; assert sys.version_info[:2]==(3,14) and sys.version_info.micro>=2 and sys.maxsize>2**32 and not sysconfig.get_config_var('Py_GIL_DISABLED'); print(sys.executable)")
		b, e := exec.Command(exe, args...).Output()
		if e == nil && filepath.IsAbs(strings.TrimSpace(string(b))) {
			return strings.TrimSpace(string(b))
		}
	}
	return ""
}
func main() {
	defer func() {
		if e := recover(); e != nil {
			say(fmt.Sprint("\nSetup stopped: ", e, "\nCheck ", filepath.Join(root, "setup.log"), "\nPress Enter to close."))
			bufio.NewReader(os.Stdin).ReadString('\n')
			os.Exit(1)
		}
	}()
	base := os.Getenv("LOCALAPPDATA")
	if base == "" {
		panic("Windows LocalAppData is unavailable")
	}
	root = filepath.Join(base, "ReelLocal")
	check(os.MkdirAll(root, 0700))
	check(os.Chdir(root))
	self, e := os.Executable()
	check(e)
	dest := filepath.Join(root, "ReelLocal.exe")
	py := filepath.Join(root, "venv", "Scripts", "python.exe")
	if strings.EqualFold(filepath.Clean(self), dest) {
		run(py, "-X", "utf8", "launch.py")
		return
	}
	log, e := os.OpenFile("setup.log", os.O_CREATE|os.O_WRONLY|os.O_TRUNC, 0600)
	check(e)
	output = io.MultiWriter(os.Stdout, log)
	say("REEL LOCAL   /   Native Voice edition   /   Windows x64 installer\nPreparing a private installation in " + root)
	arch := os.Getenv("PROCESSOR_ARCHITECTURE")
	if !strings.EqualFold(arch, "AMD64") || strings.EqualFold(os.Getenv("PROCESSOR_ARCHITEW6432"), "ARM64") {
		panic("This edition requires Windows x64")
	}
	check(fs.WalkDir(files, "app", func(name string, entry fs.DirEntry, err error) error {
		if err != nil {
			return err
		}
		dst := filepath.Join(root, filepath.FromSlash(strings.TrimPrefix(name, "app/")))
		if name == "app" {
			return nil
		}
		if entry.IsDir() {
			return os.MkdirAll(dst, 0700)
		}
		data, err := files.ReadFile(name)
		if err != nil {
			return err
		}
		return os.WriteFile(dst, data, 0600)
	}))
	say("[1/6] Checking 64-bit Python 3.14 ...")
	path := findPython()
	if path == "" {
		pkg := filepath.Join(root, "python-setup.exe")
		fetchPython(pkg)
		run(pkg, "/passive", "InstallAllUsers=0", "Include_launcher=0", "Include_pip=1", "Include_test=0", "PrependPath=0", "Shortcuts=0")
		os.Remove(pkg)
		path = findPython()
		if path == "" {
			panic("Standard 64-bit Python 3.14.2 or newer 3.14 patch could not be detected")
		}
	}
	say("Using " + path)
	run(path, "-I", "-X", "utf8", "-m", "venv", filepath.Join(root, "venv"))
	b, e := os.ReadFile(self)
	check(e)
	check(os.WriteFile(dest, b, 0700))
	run(py, "-X", "utf8", "install.py")
	say("Setup complete. Opening Reel Local. Keep this console open while editing.")
	output = os.Stdout
	log.Close()
	run(py, "-X", "utf8", "launch.py")
}
