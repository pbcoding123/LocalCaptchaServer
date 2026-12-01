# Local Captcha Server

一个本地验证码识别服务器。

发送 POST 请求至 3636 端口。
```
{"image": base64_jpeg}
```
返回
```
{"prediction": "xxxx"}
```

可以使用脚本：

```javascript
// ==UserScript==
// @name         洛谷验证码识别
// @namespace    https://github.com/pbcoding
// @version      2.3
// @description  使用 ddddocr 识别，自动识别填写洛谷的验证码
// @match        *://www.luogu.com.cn/*
// @grant        GM_xmlhttpRequest
// @connect      127.0.0.1
// @connect      localhost
// @author       pbcoding
// ==/UserScript==

(function(){
  const server = "http://127.0.0.1:3636";

  const canvas = document.createElement("canvas");
  const ctx = canvas.getContext("2d");

  function recognize(img, callback) {
    canvas.width = img.naturalWidth;
    canvas.height = img.naturalHeight;
    ctx.drawImage(img, 0, 0);
    const data = canvas.toDataURL("image/jpeg").split(",")[1];

    GM_xmlhttpRequest({
      method: "POST",
      url: server,
      headers: { "Content-Type": "application/json" },
      data: JSON.stringify({ image: data }),
      onload: (resp) => {
        try {
          const { prediction } = JSON.parse(resp.responseText);
          callback(prediction);
        } catch (e) {
          console.error("OCR 获取失败", e);
          callback("");
        }
      },
      onerror: (err) => {
        console.error("OCR 请求失败", err);
        callback("");
      },
      timeout: 5000,
    });
  }

  const handleImage = (img) => {
    const input = document.querySelector('input[placeholder*="验证码"]');
    if (!input) {
      console.warn("未找到输入框");
      return;
    }

    const run = () => {
      recognize(img, (text) => {
        input.value = text;
        input.dispatchEvent(new Event("input", { bubbles: true }));
        input.dispatchEvent(new Event("change", { bubbles: true }));
      });
    };

    if (img.complete) {
      run();
    } else {
      img.onload = run;
    }
  };

  const observer = new MutationObserver((mutations) => {
    for (const m of mutations) {
      if (m.type === "childList") {
        m.addedNodes.forEach((node) => {
          if (node.nodeType === Node.ELEMENT_NODE) {
            if (node.nodeName === "IMG" && node.src.includes("captcha")) {
              handleImage(node);
            }
            const imgs = node.querySelectorAll('img[src*="captcha"]');
            imgs.forEach(handleImage);
          }
        });
      } else if (
        m.type === "attributes" &&
        m.target.nodeName === "IMG" &&
        m.target.src.includes("captcha")
      ) {
        handleImage(m.target);
      }
    }
  });
  const root = document.querySelector("#captcha-container") || document.body;
  observer.observe(root, { childList: true, subtree: true, attributes: true });

  const existingImg = document.querySelector('img[src*="captcha"]');
  if (existingImg) {
    handleImage(existingImg);
  }
})();
```
