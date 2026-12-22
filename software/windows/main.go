//go:build windows

// SID chip compare for Windows: shows the app's single HTML file in its own window,
// using the WebView2 runtime that comes with Windows 10 and 11.
package main

import (
	_ "embed"
	"fmt"
	"net/url"
	"os"
	"path/filepath"
	"syscall"
	"unsafe"

	webview2 "github.com/jchv/go-webview2"
	"github.com/jchv/go-webview2/webviewloader"
)

//go:embed app.html
var app []byte

// Run by "-selftest report.txt": checks sound, storage and the background analysis, then closes the window.
//
//go:embed selftest.js
var selftest string

const title = "SID chip compare"

func fail(msg string) {
	t, _ := syscall.UTF16PtrFromString(title)
	m, _ := syscall.UTF16PtrFromString(msg)
	syscall.NewLazyDLL("user32.dll").NewProc("MessageBoxW").Call(0, uintptr(unsafe.Pointer(m)), uintptr(unsafe.Pointer(t)), 0x10)
	os.Exit(1)
}

// windowSize gives 1320 x 900 at 100% scaling, larger on scaled displays, and always small enough for the screen.
func windowSize() (uint, uint) {
	user32 := syscall.NewLazyDLL("user32.dll")
	metric := func(i uintptr) uint { v, _, _ := user32.NewProc("GetSystemMetrics").Call(i); return uint(v) }
	dpi := uint(96)
	if p := user32.NewProc("GetDpiForSystem"); p.Find() == nil {
		if v, _, _ := p.Call(); v > 0 {
			dpi = uint(v)
		}
	}
	return min(1320*dpi/96, metric(0)*94/100), min(900*dpi/96, metric(1)*86/100)
}

func main() {
	testing := len(os.Args) == 3 && os.Args[1] == "-selftest"
	base, err := os.UserCacheDir() // %LocalAppData%
	if err != nil {
		fail("Windows did not say where to keep the catalogue: " + err.Error())
	}
	// The catalogue lives here. The page must keep the same address between versions or its storage would be lost.
	dir := filepath.Join(base, "SID chip compare")
	page := filepath.Join(dir, "app.html")
	if err := os.MkdirAll(dir, 0o755); err != nil {
		fail("Could not create the catalogue folder: " + err.Error())
	}
	if err := os.WriteFile(page, app, 0o644); err != nil {
		fail("Could not write to the catalogue folder: " + err.Error())
	}
	if v, err := webviewloader.GetInstalledVersion(); err != nil || v == "" {
		if !testing {
			fail("This app needs the Microsoft Edge WebView2 Runtime. Get it from https://developer.microsoft.com/microsoft-edge/webview2/ and try again.")
		}
	}
	width, height := windowSize()
	w := webview2.NewWithOptions(webview2.WebViewOptions{
		AutoFocus:     true,
		DataPath:      filepath.Join(dir, "data"),
		WindowOptions: webview2.WindowOptions{Title: title, Width: width, Height: height, Center: true, IconId: 1},
	})
	if w == nil {
		fail("The app window could not be opened.")
	}
	defer w.Destroy()
	if testing {
		w.Bind("report", func(s string) {
			if err := os.WriteFile(os.Args[2], []byte(s), 0o644); err != nil {
				fmt.Fprintln(os.Stderr, err)
			}
			w.Terminate()
		})
		w.Init(selftest)
	}
	w.Navigate((&url.URL{Scheme: "file", Path: "/" + filepath.ToSlash(page)}).String())
	w.Run()
}
