/**
 * Xiaoma.js - 小马悬浮球独立组件
 * 一行代码嵌入任何网站
 * 
 * Usage:
 *   <script src="https://nav.hunanningyuan.cloud/js/xiaoma.js"></script>
 *   <script>
 *     Xiaoma.init({
 *       chatApi: '/api/xiaoma',
 *       name: '小马',
 *       color: '#FFD93D',
 *       size: 125,
 *       welcomeMessage: '你好呀~',
 *       greetingText: '',       // 聊天窗口开场白（支持多行\n）
 *       idleMessages: [],       // 闲时气泡消息数组
 *       scrollTriggers: [],     // 滚动触发气泡 [{selector, text}]
 *     });
 *   </script>
 */
(function(root) {
  'use strict';

  var Xiaoma = {
    init: function(opts) {
      opts = opts || {};
      var cfg = {
        chatApi: opts.chatApi || '/api/xiaoma',
        name: opts.name || '小马',
        version: opts.version || 'V5',
        color: opts.color || '#FFD93D',
        size: opts.size || 125,
        position: opts.position || 'right',  // 'right' 右上角, 'left' 左下角
        welcomeMessage: opts.welcomeMessage || '你好呀~',
        greetingText: opts.greetingText || '',
        idleMessages: opts.idleMessages || ['还在看？有问题随时问我~','我在这儿呢，随时可以聊~','有什么想聊的吗？'],
        scrollTriggers: opts.scrollTriggers || []
      };

      // 检测移动端
      var isMobile = /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent) || window.innerWidth <= 768;
      if (isMobile && !opts.size) {
        cfg.size = 65;
      }

      // 注入CSS
      injectCSS(cfg);
      // 创建DOM
      createDOM(cfg);
      // 启动逻辑
      startEngine(cfg);
    }
  };

  // ========== CSS注入 ==========
  function injectCSS(cfg) {
    var s = cfg.size;
    // 解析颜色配置
    var color = cfg.color || '#FFD93D';
    // 生成颜色变体
    var colorLight = "rgb(" + Math.min(255, parseInt(color.slice(1,3), 16) + 40) + "," + Math.min(255, parseInt(color.slice(3,5), 16) + 30) + "," + Math.min(255, parseInt(color.slice(5,7), 16) + 20) + ")";
    var colorMid = color;        // 中间色  
    var colorDark = color;       // 深色
    var colorDarker = color;     // 更深
    var colorDarkest = color;    // 最深
    var eyeW = Math.round(s * 0.32);
    var eyeH = Math.round(s * 0.368);
    var eyeTop = Math.round(s * 0.176);
    var eyeLeft = Math.round(s * 0.12);
    var pupilW = Math.round(s * 0.176);
    var highlightW = Math.round(s * 0.064);
    var mouthW = Math.round(s * 0.16);
    var mouthH = Math.round(s * 0.08);
    var mouthBottom = Math.round(s * 0.208);
    var mobileEyeW = Math.round(65 * 0.311);
    var mobileEyeH = Math.round(65 * 0.356);

    var css = [
      '/* ===== Xiaoma.js Component ===== */',
      ':root { --xiaoma-color: ' + color + '; }',
      '#xiaoma-creature {',
      '  position: fixed;',
      '  width: ' + s + 'px; height: ' + s + 'px;',
      '  z-index: 9999;',
      '  cursor: grab;',
      '  -webkit-tap-highlight-color: transparent;',
      '  user-select: none;',
      '  touch-action: none;',
      '}',
      '#xiaoma-creature.dragging { cursor: grabbing; }',
      '',
      '#xiaoma-glow {',
      '  position: absolute; inset: -14px; border-radius: 50%;',
      '  background: radial-gradient(circle, " + color + " 0%, transparent 70%);',
      '  animation: xBreathe 3s ease-in-out infinite;',
      '  pointer-events: none;',
      '}',
      '',
      '#xiaoma-body {',
      '  width: 100%; height: 100%; border-radius: 50%;',
      '  background: radial-gradient(circle at 38% 32%, ' + colorLight + ', ' + colorMid + ' 30%, ' + colorDark + ' 55%, ' + colorDarker + ' 85%, ' + colorDarkest + ');',
      '  box-shadow: 0 6px 24px rgba(196,168,130,0.35),',
      '              inset 0 -4px 10px rgba(0,0,0,0.2),',
      '              inset 0 4px 8px rgba(255,255,255,0.25);',
      '  position: relative;',
      '  animation: xBodyBreathe 3s ease-in-out infinite;',
      '  will-change: transform;',
      '  transition: transform 0.5s cubic-bezier(0.25, 1.5, 0.5, 1),',
      '              box-shadow 0.3s ease;',
      '}',
      '',
      '@keyframes xBreathe { 0%,100%{transform:scale(1);opacity:.55} 50%{transform:scale(1.18);opacity:.85} }',
      '@keyframes xBodyBreathe { 0%,100%{transform:scale(1)} 50%{transform:scale(1.035)} }',
      '',
      '#xiaoma-creature.chatting #xiaoma-glow { animation: xBreatheFast 1.2s ease-in-out infinite; }',
      '#xiaoma-creature.chatting #xiaoma-body { animation: xBodyBreatheFast 1.2s ease-in-out infinite; }',
      '@keyframes xBreatheFast { 0%,100%{transform:scale(1);opacity:.6} 50%{transform:scale(1.35);opacity:1} }',
      '@keyframes xBodyBreatheFast { 0%,100%{transform:scale(1)} 50%{transform:scale(1.06)} }',
      '',
      '#xiaoma-creature.hovered #xiaoma-body {',
      '  transform: scale(1.12);',
      '  box-shadow: 0 8px 32px rgba(196,168,130,0.55),',
      '              inset 0 -4px 10px rgba(0,0,0,0.2),',
      '              inset 0 4px 8px rgba(255,255,255,0.25);',
      '  transition: transform 0.5s cubic-bezier(0.25, 1.6, 0.5, 1), box-shadow 0.3s ease;',
      '}',
      '#xiaoma-creature.hovered #xiaoma-glow { opacity:1; transform:scale(1.35); }',
      '',
      '#xiaoma-creature.bounce #xiaoma-body {',
      '  animation: xBounce 0.55s cubic-bezier(0.25, 1.6, 0.5, 1);',
      '}',
      '@keyframes xBounce {',
      '  0%   { transform: scale(1) translateY(0); }',
      '  20%  { transform: scale(0.88, 1.12) translateY(4px); }',
      '  50%  { transform: scale(1.12, 0.92) translateY(-14px); }',
      '  70%  { transform: scale(0.97, 1.03) translateY(2px); }',
      '  85%  { transform: scale(1.03, 0.98) translateY(-3px); }',
      '  100% { transform: scale(1) translateY(0); }',
      '}',
      '',
      '#xiaoma-creature.startled #xiaoma-body {',
      '  animation: xStartle 0.45s cubic-bezier(0.25, 1.5, 0.5, 1);',
      '}',
      '@keyframes xStartle {',
      '  0%   { transform: scale(1) rotate(0); }',
      '  25%  { transform: scale(0.82, 1.15) rotate(-10deg); }',
      '  55%  { transform: scale(1.1, 0.9) rotate(5deg); }',
      '  100% { transform: scale(1) rotate(0); }',
      '}',
      '',
      '#xiaoma-creature.dragging #xiaoma-body {',
      '  transform: scale(0.92, 1.12);',
      '  transition: none;',
      '}',
      '#xiaoma-creature.dragging .eye { height: ' + Math.round(s * 0.4) + 'px; top: ' + Math.round(s * 0.144) + 'px; }',
      '#xiaoma-creature.dragging .pupil { width: ' + Math.round(s * 0.112) + 'px; height: ' + Math.round(s * 0.112) + 'px; }',
      '',
      '#xiaoma-creature.thrown #xiaoma-body {',
      '  transform: scale(1.18, 0.82);',
      '  transition: transform 0.12s ease-out;',
      '}',
      '',
      '#xiaoma-creature.flying .eye {',
      '  height: 6px; top: ' + Math.round(s * 0.336) + 'px; border-radius: 3px;',
      '  background: #1a1008;',
      '  border: none;',
      '}',
      '#xiaoma-creature.flying .pupil,',
      '#xiaoma-creature.flying .highlight,',
      '#xiaoma-creature.flying .eyelid { display: none; }',
      '#xiaoma-creature.flying #xiaoma-mouth {',
      '  width: 6px; height: 6px; border-radius: 50%; background: #4a3020;',
      '}',
      '',
      '#xiaoma-creature.dizzy .pupil {',
      '  animation: xDizzySpin 0.6s linear infinite;',
      '}',
      '@keyframes xDizzySpin {',
      '  0%   { transform: translate(calc(-50% + 0px), calc(-50% - 5px)); }',
      '  25%  { transform: translate(calc(-50% + 5px), calc(-50% + 0px)); }',
      '  50%  { transform: translate(calc(-50% + 0px), calc(-50% + 5px)); }',
      '  75%  { transform: translate(calc(-50% - 5px), calc(-50% + 0px)); }',
      '  100% { transform: translate(calc(-50% + 0px), calc(-50% - 5px)); }',
      '}',
      '',
      '#xiaoma-creature.settling #xiaoma-body {',
      '  transition: transform 0.6s cubic-bezier(0.25, 1.3, 0.5, 1);',
      '}',
      '',
      '/* Eyes */',
      '.eye {',
      '  position: absolute; width: ' + eyeW + 'px; height: ' + eyeH + 'px; background: #fff; border-radius: 50%;',
      '  top: ' + eyeTop + 'px; overflow: hidden;',
      '  box-shadow: inset 0 2px 6px rgba(0,0,0,0.1);',
      '  transition: transform 0.35s cubic-bezier(0.25,1.5,0.5,1), height 0.15s ease, top 0.15s ease;',
      '}',
      '.left-eye { left: ' + eyeLeft + 'px; } .right-eye { right: ' + eyeLeft + 'px; }',
      '',
      '.pupil {',
      '  position: absolute; width: ' + pupilW + 'px; height: ' + pupilW + 'px;',
      '  background: radial-gradient(circle at 42% 38%, #3a2a1a 30%, #1a1008);',
      '  border-radius: 50%; top: 50%; left: 50%; transform: translate(-50%,-50%);',
      '  transition: transform 0.08s ease-out;',
      '}',
      '.highlight {',
      '  position: absolute; width: ' + highlightW + 'px; height: ' + highlightW + 'px; background: #fff; border-radius: 50%; top: 2px; left: 3px;',
      '}',
      '.eyelid {',
      '  position: absolute; top: -1px; left: -1px; right: -1px; height: 0%;',
      '  background: #d4bf9e; border-radius: 50% 50% 0 0;',
      '  transition: height 0.12s ease;',
      '}',
      '',
      '/* Blink */',
      '#xiaoma-creature.blinking .eye { height: 3px !important; top: ' + Math.round(s * 0.352) + 'px !important; transition: height 0.07s ease, top 0.07s ease; }',
      '#xiaoma-creature.blinking .pupil, #xiaoma-creature.blinking .highlight, #xiaoma-creature.blinking .eyelid { opacity: 0; }',
      '',
      '/* Chat smile eyes */',
      '#xiaoma-creature.chatting .eye {',
      '  height: 10px; top: ' + Math.round(s * 0.304) + 'px; border-radius: 8px 8px 50% 50%; background: transparent;',
      '  border-bottom: 4px solid #1a1008;',
      '}',
      '#xiaoma-creature.chatting .pupil, #xiaoma-creature.chatting .highlight, #xiaoma-creature.chatting .eyelid { display: none; }',
      '',
      '#xiaoma-creature.hovered .eye { transform: scale(1.15); }',
      '',
      '/* Mouth */',
      '#xiaoma-mouth {',
      '  position: absolute; bottom: ' + mouthBottom + 'px; left: 50%; transform: translateX(-50%);',
      '  width: ' + mouthW + 'px; height: ' + mouthH + 'px; border-radius: 0 0 14px 14px; background: #6b4f30;',
      '  transition: all 0.3s cubic-bezier(0.25, 1.5, 0.5, 1);',
      '}',
      '#xiaoma-creature.chatting #xiaoma-mouth { width: 28px; height: 12px; border-radius: 0 0 16px 16px; }',
      '#xiaoma-creature.yawning #xiaoma-mouth { width: 28px; height: 24px; border-radius: 50%; background: #4a3020; }',
      '',
      '/* Daydream */',
      '#xiaoma-creature.daydreaming .pupil { animation: xDaydream 4s ease-in-out infinite; }',
      '@keyframes xDaydream { 0%,100%{transform:translate(-50%,-50%)} 30%{transform:translate(-42%,-46%)} 70%{transform:translate(-58%,-54%)} }',
      '',
      '/* Bubble */',
      '#xiaoma-bubble {',
      '  position: fixed; z-index: 9998; background: #1a1a2e; border: 1.5px solid rgba(196,168,130,0.45);',
      '  border-radius: 14px; padding: 10px 14px; color: #e8e2db; font-size: 13px; line-height: 1.5;',
      '  max-width: 240px; box-shadow: 0 4px 16px rgba(0,0,0,0.4);',
      '  opacity: 0; transform: scale(0.8) translateY(6px);',
      '  transition: opacity 0.35s ease, transform 0.4s cubic-bezier(0.25, 1.5, 0.5, 1);',
      '  pointer-events: none;',
      '}',
      '#xiaoma-bubble.show { opacity: 1; transform: scale(1) translateY(0); pointer-events: auto; }',
      '#xiaoma-bubble-tail {',
      '  position: absolute; bottom: -7px; right: 20px; width: 12px; height: 12px;',
      '  background: #1a1a2e; border-right: 1.5px solid rgba(196,168,130,0.45);',
      '  border-bottom: 1.5px solid rgba(196,168,130,0.45); transform: rotate(45deg);',
      '}',
      '',
      '#xiaoma-bubble-hint {',
      '  position: fixed; z-index: 9997; width: 30px; height: 30px; background: #1a1a2e;',
      '  border: 1.5px solid rgba(196,168,130,0.35); border-radius: 50%;',
      '  display: flex; align-items: center; justify-content: center; font-size: 14px;',
      '  opacity: 0; transform: scale(0);',
      '  transition: opacity 0.3s ease, transform 0.35s cubic-bezier(0.25, 1.5, 0.5, 1);',
      '  cursor: pointer; box-shadow: 0 2px 8px rgba(0,0,0,0.3);',
      '}',
      '#xiaoma-bubble-hint.show { opacity: 1; transform: scale(1); }',
      '',
      '/* Chat Window */',
      '#xiaoma-chat-window {',
      '  position: fixed; width: 380px; max-height: 540px; border-radius: 14px;',
      '  background: #1a1a2e; border: 1px solid rgba(196,168,130,0.25);',
      '  box-shadow: 0 8px 32px rgba(0,0,0,0.5); z-index: 9998;',
      '  display: flex; flex-direction: column; overflow: hidden;',
      '  animation: xSlideUp 0.35s cubic-bezier(0.25, 1.5, 0.5, 1);',
      '}',
      '@keyframes xSlideUp { from{opacity:0;transform:translateY(20px) scale(.93)} to{opacity:1;transform:translateY(0) scale(1)} }',
      '',
      '#xiaoma-chat-header {',
      '  display: flex; justify-content: space-between; align-items: center; padding: 14px 18px;',
      '  background: linear-gradient(135deg, #252220, #1a1714); border-bottom: 1px solid rgba(196,168,130,0.2);',
      '  color: #c4a882; font-weight: 600; font-size: 14px;',
      '}',
      '#xiaoma-chat-close { cursor: pointer; font-size: 18px; opacity: 0.6; transition: opacity 0.2s; }',
      '#xiaoma-chat-close:hover { opacity: 1; }',
      '',
      '#xiaoma-chat-messages { flex: 1; overflow-y: auto; padding: 14px 16px; max-height: 380px; min-height: 200px; }',
      '#xiaoma-chat-messages::-webkit-scrollbar { width: 4px; }',
      '#xiaoma-chat-messages::-webkit-scrollbar-thumb { background: rgba(196,168,130,0.3); border-radius: 2px; }',
      '',
      '.xiaoma-msg {',
      '  margin-bottom: 10px; padding: 10px 14px; border-radius: 10px; font-size: 13.5px; line-height: 1.55;',
      '  max-width: 88%; word-wrap: break-word; white-space: pre-wrap;',
      '}',
      '.xiaoma-msg.bot { background: #252840; color: #e8e2db; border-bottom-left-radius: 3px; }',
      '.xiaoma-msg.user { background: linear-gradient(135deg, #c4a882, #a0845c); color: #1a1714; border-bottom-right-radius: 3px; margin-left: auto; }',
      '.xiaoma-msg.typing { color: #9e958c; font-style: italic; }',
      '.xiaoma-msg.system { background: #1a2a1a; color: #8bc34a; font-size: 12px; padding: 6px 10px; text-align: center; border-radius: 8px; max-width: 100%; margin: 8px auto; }',
      '',
      '#xiaoma-chat-input-area {',
      '  display: flex; padding: 12px 14px; border-top: 1px solid rgba(196,168,130,0.15); background: #15131f; gap: 8px;',
      '}',
      '#xiaoma-chat-input {',
      '  flex: 1; padding: 10px 14px; border-radius: 8px; border: 1px solid rgba(196,168,130,0.25);',
      '  background: #1a1a2e; color: #e8e2db; font-size: 13.5px; outline: none; transition: border-color 0.2s;',
      '}',
      '#xiaoma-chat-input:focus { border-color: rgba(196,168,130,0.5); }',
      '#xiaoma-chat-input::placeholder { color: #6a6460; }',
      '#xiaoma-chat-send {',
      '  padding: 10px 18px; border-radius: 8px; background: linear-gradient(135deg, #c4a882, #a0845c);',
      '  color: #1a1714; border: none; font-weight: 600; font-size: 13.5px; cursor: pointer; transition: opacity 0.2s;',
      '}',
      '#xiaoma-chat-send:hover { opacity: 0.85; }',
      '#xiaoma-chat-send:disabled { opacity: 0.5; cursor: not-allowed; }',
      '',
      '@media (max-width: 480px) {',
      '  #xiaoma-creature { width: 65px; height: 65px; }',
      '  .eye { width: ' + mobileEyeW + 'px; height: ' + mobileEyeH + 'px; top: 12px; }',
      '  .left-eye { left: 8px; } .right-eye { right: 8px; }',
      '  .pupil { width: 11px; height: 11px; } .highlight { width: 4px; height: 4px; }',
      '  #xiaoma-mouth { bottom: 13px; width: 10px; height: 5px; }',
      '  #xiaoma-chat-window { width: 300px; max-width: 90vw; max-height: 50vh; border-radius: 10px; }',
      '  #xiaoma-chat-header { padding: 10px 14px; font-size: 13px; cursor: move; }',
      '  #xiaoma-chat-messages { padding: 10px 12px; max-height: 200px; min-height: 120px; }',
      '  #xiaoma-chat-input-area { padding: 8px 10px; }',
      '  #xiaoma-chat-input { padding: 8px 10px; font-size: 13px; }',
      '  #xiaoma-chat-send { padding: 8px 14px; font-size: 13px; }',
      '}',
      '@media print { #xiaoma-creature, #xiaoma-chat-window, #xiaoma-bubble, #xiaoma-bubble-hint { display: none !important; } }'
    ].join('\n');

    var style = document.createElement('style');
    style.textContent = css;
    document.head.appendChild(style);
  }

  // ========== DOM创建 ==========
  function createDOM(cfg) {
    // 小马本体
    var creature = el('div', {id: 'xiaoma-creature'});
    creature.innerHTML = [
      '<div id="xiaoma-glow"></div>',
      '<div id="xiaoma-body">',
      '  <div class="eye left-eye"><div class="pupil"><div class="highlight"></div></div><div class="eyelid"></div></div>',
      '  <div class="eye right-eye"><div class="pupil"><div class="highlight"></div></div><div class="eyelid"></div></div>',
      '  <div id="xiaoma-mouth"></div>',
      '</div>'
    ].join('\n');

    // 气泡
    var bubble = el('div', {id: 'xiaoma-bubble'});
    bubble.innerHTML = '<span id="xiaoma-bubble-text"></span><div id="xiaoma-bubble-tail"></div>';
    var bubbleHint = el('div', {id: 'xiaoma-bubble-hint'});
    bubbleHint.textContent = '💬';

    // 聊天窗口
    var chatWin = el('div', {id: 'xiaoma-chat-window'});
    chatWin.style.display = 'none';
    chatWin.innerHTML = [
      '<div id="xiaoma-chat-header">',
      '  <span>' + cfg.name + cfg.version + ' 🐴</span>',
      '  <span id="xiaoma-chat-close">✕</span>',
      '</div>',
      '<div id="xiaoma-chat-messages"></div>',
      '<div id="xiaoma-chat-input-area">',
      '  <input type="text" id="xiaoma-chat-input" placeholder="跟' + cfg.name + '聊两句..." maxlength="500">',
      '  <button id="xiaoma-chat-send">发送</button>',
      '</div>'
    ].join('\n');

    document.body.appendChild(creature);
    document.body.appendChild(bubble);
    document.body.appendChild(bubbleHint);
    document.body.appendChild(chatWin);
  }

  function el(tag, attrs) {
    var e = document.createElement(tag);
    if (attrs) {
      for (var k in attrs) {
        if (attrs.hasOwnProperty(k)) e.setAttribute(k, attrs[k]);
      }
    }
    return e;
  }

  // ========== 核心引擎 ==========
  function startEngine(cfg) {
    // ===== 访客记忆 =====
    var VS = 'xiaoma_visitor';
    function getVisitor(){ try{return JSON.parse(localStorage.getItem(VS))||{};}catch(e){return {};} }
    function saveVisitor(v){ try{localStorage.setItem(VS,JSON.stringify(v));}catch(e){} }
    function initVisitor(){ var v=getVisitor();var now=new Date();v.visits=(v.visits||0)+1;v.lastVisit=now.toISOString();if(!v.firstVisit)v.firstVisit=now.toISOString();saveVisitor(v);return v; }
    var visitor=initVisitor(), visitCount=visitor.visits||1;
    
    // 访客记忆问候
    var welcomeMessages = [
      '欢迎回来！你已经来看过我 ' + visitCount + ' 次啦~',
      '嗨！第 ' + visitCount + ' 次见面了呢！',
      '又见到你了！这是我们第 ' + visitCount + ' 次相遇~',
      '你来了 ' + visitCount + ' 次了，谢谢你记得我！',
    ];
    if(visitCount > 1){
      cfg.welcomeMessage = welcomeMessages[Math.floor(Math.random() * welcomeMessages.length)];
    }
    
    // 被扔时的尖叫函数
    function playThrowSound(){
      var screams = ['啊~！', '哎呀~！', '呜哇~！', '呃~！'];
      var scream = screams[Math.floor(Math.random() * screams.length)];
      showBubble(scream, 2000);
      if(window.__xiaoma_tracker) window.__xiaoma_tracker.recordThrow();
    }
    
    // 显示气泡
    function showBubble(text, duration){
      var bubble=document.createElement('div');
      bubble.style.cssText='position:fixed;top:50%;left:50%;transform:translate(-50%,-50%);background:rgba(255,215,0,0.95);color:#000;padding:12px 20px;border-radius:20px;font-size:16px;font-weight:bold;z-index:100000;box-shadow:0 4px 20px rgba(0,0,0,0.3);animation:fadeInOut 2s forwards;';
      bubble.textContent=text;
      var style=document.createElement('style');
      style.textContent='@keyframes fadeInOut{0%{opacity:0;transform:translate(-50%,-50%) scale(0.5);}20%{opacity:1;transform:translate(-50%,-50%) scale(1.1);}30%{transform:translate(-50%,-50%) scale(1);}80%{opacity:1;}100%{opacity:0;transform:translate(-50%,-50%) scale(0.8);}}';
      document.head.appendChild(style);
      document.body.appendChild(bubble);
      setTimeout(function(){ bubble.remove(); }, duration||2000);
    }

    // ========== 访客行为追踪系统 V2 ==========
    (function(){
      var _throwCount = 0;
      function generateFingerprint(){
        var canvas=document.createElement('canvas');
        var ctx=canvas.getContext('2d');
        ctx.textBaseline='top';ctx.font='14px Arial';ctx.fillText('fp_'+visitCount,2,2);
        var cd=canvas.toDataURL();
        var fp=cd.length+'|'+screen.width+'x'+screen.height+'|'+screen.colorDepth+'|'+navigator.language+'|'+(navigator.hardwareConcurrency||0);
        var hash=0;for(var i=0;i<fp.length;i++){var ch=fp.charCodeAt(i);hash=((hash<<5)-hash)+ch;hash=hash&hash;}
        return 'v_'+Math.abs(hash).toString(36);
      }
      var _visitorId=generateFingerprint();
      var _sessionStart=Date.now();
      var _maxScroll=0;
      var _chatOpenCount=0;
      var _clickCount=0;
      var _dragCount=0;
      var _chatLogs=[];
      var _trackApi=(cfg.chatApi||'/api/xiaoma').replace('/xiaoma','/visitor/track');

      // ===== V2增强：Section停留时间追踪 =====
      var _sectionTimes={};  // {sectionName: totalMs}
      var _currentSection=null;
      var _sectionEnterTime=Date.now();
      function _updateSectionTime(){
        if(_currentSection && _sectionTimes[_currentSection]){
          _sectionTimes[_currentSection]+=Date.now()-_sectionEnterTime;
        }else if(_currentSection){
          _sectionTimes[_currentSection]=Date.now()-_sectionEnterTime;
        }
        _sectionEnterTime=Date.now();
      }
      // 通过IntersectionObserver检测section可见性
      function _initSectionTracking(){
        var sections=document.querySelectorAll('section,.section,.reveal,[class*="section"]');
        if(!sections.length)return;
        var observer=new IntersectionObserver(function(entries){
          entries.forEach(function(entry){
            var el=entry.target;
            // 获取section名称
            var titleEl=el.querySelector('.section-title,h2,h3')||el;
            var name=titleEl.textContent.trim().substring(0,30)||('sec_'+Array.prototype.indexOf.call(sections,el));
            if(entry.isIntersecting && entry.intersectionRatio>=0.4){
              _updateSectionTime();
              _currentSection=name;
              _sectionEnterTime=Date.now();
              if(!_sectionTimes[name])_sectionTimes[name]=0;
            }else if(_currentSection===name){
              _updateSectionTime();
              _currentSection=null;
            }
          });
        },{threshold:[0.4]});
        sections.forEach(function(s){observer.observe(s);});
      }
      // 延迟1秒启动section追踪，等DOM渲染完
      setTimeout(_initSectionTracking,1000);

      // ===== V2增强：鼠标热力区域 =====
      var _heatmap={};  // {gridKey: count}
      var _heatmapSampleTimer=null;
      function _recordHeatmap(){
        var gx=Math.floor(mouseX/100);
        var gy=Math.floor(mouseY/100);
        var key=gx+'_'+gy;
        _heatmap[key]=(_heatmap[key]||0)+1;
      }
      // 每500ms采样一次鼠标位置
      _heatmapSampleTimer=setInterval(_recordHeatmap,500);
      // 触摸也追踪
      document.addEventListener('touchmove',function(e){
        if(e.touches.length>0){
          mouseX=e.touches[0].clientX;
          mouseY=e.touches[0].clientY;
        }
      },{passive:true});

      // ===== V2增强：气泡点击追踪 =====
      var _bubbleClickCount=0;
      // Hook bubbleHint click
      var _origBubbleHintClick=null;

      // ===== V2增强：PDF下载 & 长截图追踪 =====
      var _pdfDownloaded=false;
      var _screenshotTaken=false;
      // 监听PDF下载按钮点击
      setTimeout(function(){
        var pdfBtn=document.getElementById('btnDownloadPDF');
        if(pdfBtn){
          pdfBtn.addEventListener('click',function(){
            _pdfDownloaded=true;
          },{capture:true});
        }
        var ssBtn=document.getElementById('btnScreenshot');
        if(ssBtn){
          ssBtn.addEventListener('click',function(){
            _screenshotTaken=true;
          },{capture:true});
        }
      },2000);

      // ===== V2增强：离开原因推测 =====
      var _exitReason='natural';  // natural | external_link | closed_tab
      // 检测外链点击
      document.addEventListener('click',function(e){
        var el=e.target;
        // 向上查找a标签
        while(el && el.tagName!=='A')el=el.parentElement;
        if(el && el.tagName==='A'){
          var href=el.getAttribute('href')||'';
          if(href && !href.startsWith('#') && !href.startsWith('javascript')){
            var loc=window.location.hostname;
            try{var u=new URL(href,window.location.href);if(u.hostname!==loc)_exitReason='external_link';}catch(ex){}
          }
        }
      },{capture:true});

      // ===== V2增强：首次互动延迟 =====
      var _firstInteractionTime=null;

      // ===== 滚动追踪 =====
      window.addEventListener('scroll',function(){
        var docH=document.documentElement.scrollHeight-window.innerHeight;
        if(docH>0){var pct=Math.round((window.scrollY/docH)*100);if(pct>_maxScroll)_maxScroll=pct;}
      },{passive:true});

      function sendTracking(){
        // 更新当前section停留时间
        _updateSectionTime();
        // 停止热力采样
        clearInterval(_heatmapSampleTimer);
        
        var duration=Math.round((Date.now()-_sessionStart)/1000);
        
        // 计算首互动延迟
        var firstInteractionDelay=_firstInteractionTime?Math.round((_firstInteractionTime-_sessionStart)/1000):-1;
        
        // 将section时间转为秒
        var sectionDurations={};
        for(var k in _sectionTimes){if(_sectionTimes.hasOwnProperty(k))sectionDurations[k]=Math.round(_sectionTimes[k]/1000);}
        
        // 热力图取top5区域
        var heatmapTop=[];
        for(var k in _heatmap){
          if(_heatmap.hasOwnProperty(k))heatmapTop.push({area:k,count:_heatmap[k]});
        }
        heatmapTop.sort(function(a,b){return b.count-a.count;});
        
        var payload={
          visitor_id:_visitorId,
          page_url:window.location.href,
          referrer:document.referrer||'',
          duration:duration,
          max_scroll:_maxScroll,
          exit_reason:_exitReason,
          first_interaction_delay:firstInteractionDelay,
          section_durations:sectionDurations,
          heatmap_top:heatmapTop.slice(0,8),
          interactions:{
            clicks:_clickCount,
            drags:_dragCount,
            chat_open_count:_chatOpenCount,
            chat_messages:_chatLogs.slice(-20),
            bubble_clicks:_bubbleClickCount,
            pdf_downloaded:_pdfDownloaded,
            screenshot_taken:_screenshotTaken
          },
          device:{
            screen:screen.width+'x'+screen.height,
            color_depth:screen.colorDepth,
            language:navigator.language,
            hardware_cores:navigator.hardwareConcurrency||0,
            is_mobile:/Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent),
            user_agent:navigator.userAgent.substring(0,200),
            pixel_ratio:window.devicePixelRatio||1
          },
          timestamp:new Date().toISOString()
        };
        if(navigator.sendBeacon){
          var blob=new Blob([JSON.stringify(payload)],{type:'application/json'});
          navigator.sendBeacon(_trackApi,blob);
        }else{
          try{var xhr=new XMLHttpRequest();xhr.open('POST',_trackApi,false);xhr.setRequestHeader('Content-Type','application/json');xhr.send(JSON.stringify(payload));}catch(e){}
        }
      }
      window.addEventListener('beforeunload',sendTracking);
      window.addEventListener('pagehide',sendTracking);

      window.__xiaoma_tracker={
        recordChatOpen:function(){_chatOpenCount++;if(!_firstInteractionTime)_firstInteractionTime=Date.now();},
        recordClick:function(){_clickCount++;if(!_firstInteractionTime)_firstInteractionTime=Date.now();},
        recordDrag:function(){_dragCount++;if(!_firstInteractionTime)_firstInteractionTime=Date.now();},
        recordThrow:function(){_throwCount++;},
        recordChat:function(u,b){_chatLogs.push({user:(u||'').substring(0,200),bot:(b||'').substring(0,200)});},
        recordBubbleClick:function(){_bubbleClickCount++;},
        getVisitorId:function(){return _visitorId;}
      };
    })();


    function formatLastTime(iso){ if(!iso)return '';var d=new Date(iso);return (d.getMonth()+1)+'月'+d.getDate()+'日'+d.getHours()+'点'+d.getMinutes()+'分'; }

    // ===== 状态 =====
    var isMobile = /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent) || window.innerWidth <= 768;
    var chatOpen=false, chatHistory=[], greetingLoaded=false;
    var mouseX=window.innerWidth/2, mouseY=window.innerHeight/2;
    var prevMouseX=mouseX, prevMouseY=mouseY, mouseSpeed=0;
    var isHovering=false, lastInteraction=Date.now(), isMoving=false, moveDir=0;
    var wanderTimer=null, blinkTimer=null;

    // ===== DOM refs =====
    var creature=document.getElementById('xiaoma-creature');
    var bubble=document.getElementById('xiaoma-bubble');
    var bubbleText=document.getElementById('xiaoma-bubble-text');
    var bubbleHint=document.getElementById('xiaoma-bubble-hint');
    var chatWin=document.getElementById('xiaoma-chat-window');
    var chatClose=document.getElementById('xiaoma-chat-close');
    var chatInput=document.getElementById('xiaoma-chat-input');
    var chatSend=document.getElementById('xiaoma-chat-send');
    var msgDiv=document.getElementById('xiaoma-chat-messages');
    var pupils=creature.querySelectorAll('.pupil');
    var isMobile = /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent) || window.innerWidth <= 768;

    // ===== 物理引擎 =====
    var physics={
      x: window.innerWidth-cfg.size-20, 
      y: cfg.position === 'right' ? 80 : window.innerHeight-cfg.size-30,  // 初始位置
      vx: 0, vy: 0,
      friction: 0.96,
      bounce: 0.65,
      settleThreshold: 0.5,
      isFlying: false,
      isDragging: false,
      dragStartX: 0, dragStartY: 0,
      dragOffsetX: 0, dragOffsetY: 0,
      lastDragX: 0, lastDragY: 0,
      lastDragTime: 0,
      throwVx: 0, throwVy: 0,
      bounceCount: 0,
      raf: null
    };

    // 初始位置
    creature.style.left=physics.x+'px'; creature.style.top=physics.y+'px';
    // Mobile: override position to fixed bottom-right
    if(isMobile){creature.style.cssText='position:fixed;right:16px;bottom:80px;width:65px;height:65px;z-index:99999;';}
    creature.style.transition='none';

    function setPos(x,y){
      physics.x=x; physics.y=y;
      if(isMobile)return; // Skip physics on mobile
      creature.style.left=x+'px'; creature.style.top=y+'px';
    }
    function getS(){return window.innerWidth<=768?90:cfg.size;}
    function getH(){return getS()/2;}
    function clampX(x){var s=getS();return Math.max(5,Math.min(window.innerWidth-s-5,x));}
    function clampY(y){var s=getS();return Math.max(5,Math.min(window.innerHeight-s-5,y));}

    // ===== 物理循环 =====
    function physicsLoop(){
      if(physics.isDragging){physics.raf=requestAnimationFrame(physicsLoop);return;}
      if(!physics.isFlying){physics.raf=null;return;}
      var s=getS();
      physics.vx *= physics.friction;
      physics.vy *= physics.friction;
      physics.vy += 0.15;
      var nx = physics.x + physics.vx;
      var ny = physics.y + physics.vy;
      var hitEdge = false;

      if(nx < 0){ nx=0; physics.vx=-physics.vx*physics.bounce; hitEdge=true; physics.bounceCount++; }
      if(nx>window.innerWidth-s){nx=window.innerWidth-s; physics.vx=-physics.vx*physics.bounce; hitEdge=true; physics.bounceCount++; }
      if(ny < 0){ ny=0; physics.vy=-physics.vy*physics.bounce; hitEdge=true; physics.bounceCount++; }
      if(ny>window.innerHeight-s){ny=window.innerHeight-s; physics.vy=-physics.vy*physics.bounce; hitEdge=true; physics.bounceCount++; }

      setPos(nx, ny);
      // 飞行时倾斜
      if(physics.isFlying && speed > 2){
        var angle = Math.atan2(physics.vy, physics.vx) * 180 / Math.PI;
        creature.style.transform = 'rotate(' + (angle * 0.3) + 'deg)';
      } else {
        creature.style.transform = '';
      }

      if(hitEdge){
        creature.classList.remove('thrown');
        var body=document.getElementById('xiaoma-body');
        if(Math.abs(physics.vx) < Math.abs(physics.vy)){
          body.style.transform='scale(1.15, 0.8)';
        } else {
          body.style.transform='scale(0.8, 1.15)';
        }
        if(physics.bounceCount >= 2 && !creature.classList.contains('dizzy')){
          creature.classList.add('dizzy');
        }
        setTimeout(function(){ body.style.transform=''; }, 120);
      }

      var speed=Math.sqrt(physics.vx*physics.vx + physics.vy*physics.vy);
      if(speed < physics.settleThreshold){
        physics.isFlying=false;
        physics.vx=0; physics.vy=0;
        creature.classList.remove('flying','thrown');
        settleAnimation();
        if(physics.bounceCount>=2){
          setTimeout(function(){
            creature.classList.remove('dizzy');
            doBlink();
          }, 800);
        }
        physics.bounceCount=0;
        physics.raf=null;
        return;
      }
      physics.raf=requestAnimationFrame(physicsLoop);
    }

    function settleAnimation(){
      var body=document.getElementById('xiaoma-body');
      var steps=[
        {t:0,   sx:1.08,sy:0.92},
        {t:120, sx:0.96,sy:1.04},
        {t:240, sx:1.03,sy:0.97},
        {t:360, sx:0.99,sy:1.01},
        {t:480, sx:1,   sy:1}
      ];
      steps.forEach(function(s){
        setTimeout(function(){ body.style.transform='scale('+s.sx+','+s.sy+')'; }, s.t);
      });
      setTimeout(function(){ body.style.transform=''; }, 520);
    }

    // ===== 拖拽系统 =====
    function onDragStart(cx,cy){
      physics.isDragging=true;
      if(window.__xiaoma_tracker)window.__xiaoma_tracker.recordDrag();
      physics.dragOffsetX = cx - physics.x;
      physics.dragOffsetY = cy - physics.y;
      physics.lastDragX=cx; physics.lastDragY=cy;
      physics.lastDragTime=Date.now();
      physics.throwVx=0; physics.throwVy=0;
      creature.classList.add('dragging');
      creature.classList.remove('flying','thrown','dizzy','wandering');
      if(physics.raf){ cancelAnimationFrame(physics.raf); physics.raf=null; }
      physics.isFlying=false;
      lastInteraction=Date.now();
    }

    function onDragMove(cx,cy){
      if(!physics.isDragging) return;
      var now=Date.now();
      var dt=Math.max(now-physics.lastDragTime, 1);
      var dx=cx-physics.lastDragX, dy=cy-physics.lastDragY;
      var factor=0.4;
      physics.throwVx = physics.throwVx*(1-factor) + (dx/dt*16)*factor;
      physics.throwVy = physics.throwVy*(1-factor) + (dy/dt*16)*factor;
      physics.lastDragX=cx; physics.lastDragY=cy;
      physics.lastDragTime=now;
      var nx=cx-physics.dragOffsetX, ny=cy-physics.dragOffsetY;
      setPos(clampX(nx), clampY(ny));
    }

    function onDragEnd(){
      if(!physics.isDragging) return;
      physics.isDragging=false;
      creature.classList.remove('dragging');
      creature.classList.add('thrown');
      setTimeout(function(){ creature.classList.remove('thrown'); }, 150);

      var speed=Math.sqrt(physics.throwVx*physics.throwVx + physics.throwVy*physics.throwVy);
      if(speed > 3){
        physics.vx=physics.throwVx;
        physics.vy=physics.throwVy;
        physics.isFlying=true;
        physics.bounceCount=0;
        creature.classList.add('flying');
        // 被扔时的尖叫声
        playThrowSound();
        physics.raf=requestAnimationFrame(physicsLoop);
      } else {
        if(speed < 1.5){
          handleCreatureClick();
        }
      }
    }

    // 鼠标拖拽
    creature.addEventListener('mousedown', function(e){
      e.preventDefault(); e.stopPropagation();
      onDragStart(e.clientX, e.clientY);
    });
    document.addEventListener('mousemove', function(e){
      mouseX=e.clientX; mouseY=e.clientY;
      if(physics.isDragging){ onDragMove(e.clientX, e.clientY); return; }
      var r=creature.getBoundingClientRect();
      var dist=Math.sqrt(Math.pow(mouseX-r.left-getH(),2)+Math.pow(mouseY-r.top-getH(),2));
      if(dist<90 && !isHovering){ isHovering=true; creature.classList.add('hovered'); }
      else if(dist>=130 && isHovering){ isHovering=false; creature.classList.remove('hovered'); }
      var dx=mouseX-prevMouseX, dy=mouseY-prevMouseY;
      var ms=Math.sqrt(dx*dx+dy*dy);
      if(ms>70 && dist<110 && dist>30 && !physics.isFlying) startle();
      prevMouseX=mouseX; prevMouseY=mouseY;
      lastInteraction=Date.now();
    });
    document.addEventListener('mouseup', function(){ if(physics.isDragging) onDragEnd(); });

    // 触摸拖拽
    creature.addEventListener('touchstart', function(e){
      e.preventDefault(); e.stopPropagation();
      var t=e.touches[0]; onDragStart(t.clientX, t.clientY);
    }, {passive:false});
    document.addEventListener('touchmove', function(e){
      if(!physics.isDragging) return;
      var t=e.touches[0]; onDragMove(t.clientX, t.clientY);
    }, {passive:true});
    document.addEventListener('touchend', function(){ if(physics.isDragging) onDragEnd(); });

    // ===== 眼睛追踪 =====
    function updateEyes(){
      var r=creature.getBoundingClientRect();
      var ccx=r.left+getH(), ccy=r.top+getH();
      var lx,ly;
      if(physics.isDragging){ lx=mouseX; ly=mouseY; }
      else if(physics.isFlying){ lx=ccx+physics.vx*3; ly=ccy+physics.vy*3; }
      else if(isMoving){ lx=ccx+Math.cos(moveDir)*100; ly=ccy+Math.sin(moveDir)*100; }
      else { lx=mouseX; ly=mouseY; }
      var dx=lx-ccx, dy=ly-ccy;
      var ang=Math.atan2(dy,dx), d=Math.min(Math.sqrt(dx*dx+dy*dy)/300,1), mo=5;
      var ox=Math.cos(ang)*mo*d, oy=Math.sin(ang)*mo*d;
      pupils.forEach(function(p){ p.style.transform='translate(calc(-50% + '+ox+'px), calc(-50% + '+oy+'px))'; });
    }

    // ===== 眨眼 =====
    function doBlink(){
      if(chatOpen) return;
      creature.classList.add('blinking');
      setTimeout(function(){ creature.classList.remove('blinking'); }, 150);
      scheduleBlink();
    }
    function scheduleBlink(){ clearTimeout(blinkTimer); blinkTimer=setTimeout(doBlink, 3000+Math.random()*2000); }
    scheduleBlink();

    // ===== 打哈欠 =====
    function doYawn(){ if(chatOpen)return; creature.classList.add('yawning'); setTimeout(function(){ creature.classList.remove('yawning'); },1800); }

    // ===== 吓一跳 =====
    function startle(){
      if(creature.classList.contains('startled')||physics.isFlying) return;
      creature.classList.add('startled');
      var r=creature.getBoundingClientRect();
      var dx=parseFloat(creature.style.left)+getH()-mouseX,dy=parseFloat(creature.style.top)+getH()-mouseY;
      var a=Math.atan2(dy,dx);
      setPos(clampX(physics.x+Math.cos(a)*30), clampY(physics.y+Math.sin(a)*30));
      setTimeout(function(){ creature.classList.remove('startled'); }, 450);
    }

    // ===== 自主行为系统 =====
    var behaviors=[
      {name:'peek',     weight:20},
      {name:'stroll',   weight:25},
      {name:'curious',  weight:15},
      {name:'climb',    weight:10},
      {name:'bounce',   weight:10},
      {name:'nap',      weight:12},
      {name:'shy',      weight:8},
    ];

    function pickBehavior(){
      var total=0;
      behaviors.forEach(function(b){total+=b.weight;});
      var r=Math.random()*total, acc=0;
      for(var i=0;i<behaviors.length;i++){
        acc+=behaviors[i].weight;
        if(r<acc) return behaviors[i].name;
      }
      return 'stroll';
    }

    function wander(){
      if(chatOpen||physics.isFlying||physics.isDragging){scheduleWander();return;}
      var bh=pickBehavior();
      var s=getS(), h=getH(), W=window.innerWidth, H=window.innerHeight;
      var body=document.getElementById('xiaoma-body');

      if(bh==='peek'){
        var corners=[[10,10],[W-s-10,10],[10,H-s-10],[W-s-10,H-s-10]];
        var c=corners[Math.floor(Math.random()*4)];
        isMoving=true; moveDir=Math.atan2(c[1]-physics.y,c[0]-physics.x);
        creature.style.transition='left 0.8s cubic-bezier(0.22,1,0.36,1), top 0.8s cubic-bezier(0.22,1,0.36,1)';
        body.style.transform='scale(0.95,1.06) rotate('+Math.round(Math.cos(moveDir)*8)+'deg)';
        setPos(clampX(c[0]),clampY(c[1]));
        setTimeout(function(){
          isMoving=false;creature.style.transition='none';body.style.transform='';
          setTimeout(function(){
            body.style.transition='transform 0.4s cubic-bezier(0.25,1.5,0.5,1)';
            body.style.transform='rotate('+(Math.random()>0.5?8:-8)+'deg)';
            setTimeout(function(){body.style.transform='';},2000);
          },300);
        },900);

      }else if(bh==='stroll'){
        isMoving=true;
        var nx=W*0.3+Math.random()*W*0.4, ny=H*0.5+Math.random()*H*0.3;
        moveDir=Math.atan2(ny-physics.y,nx-physics.x);
        var tilt=Math.round(Math.cos(moveDir)*10);
        creature.style.transition='left 3.5s cubic-bezier(0.34,1.56,0.64,1), top 3.5s cubic-bezier(0.34,1.56,0.64,1)';
        body.style.transform='rotate('+tilt+'deg)';
        setPos(clampX(nx),clampY(ny));
        var hopInt=setInterval(function(){
          body.style.transform='scale(1,0.96) translateY(-2px) rotate('+tilt+'deg)';
          setTimeout(function(){body.style.transform='scale(1.01,0.99) rotate('+tilt+'deg)';},250);
          setTimeout(function(){body.style.transform='rotate('+tilt+'deg)';},400);
        },700);
        setTimeout(function(){
          isMoving=false;creature.style.transition='none';clearInterval(hopInt);
          body.style.transition='transform 0.5s cubic-bezier(0.25,1.5,0.5,1)';
          body.style.transform='rotate(0deg)';
          setTimeout(function(){body.style.transform='';},500);
        },3800);

      }else if(bh==='curious'){
        isMoving=true;
        var titleEl=document.querySelector('.name')||document.querySelector('.header')||document.querySelector('h1');
        var tx=60, ty=60;
        if(titleEl){
          var tr=titleEl.getBoundingClientRect();
          tx=tr.right+20; ty=tr.top+tr.height/2-h;
        }
        moveDir=Math.atan2(ty-physics.y,tx-physics.x);
        var lean=Math.round(Math.cos(moveDir)*15);
        creature.style.transition='left 1.2s cubic-bezier(0.22,1,0.36,1), top 1.2s cubic-bezier(0.22,1,0.36,1)';
        body.style.transform='scale(0.95,1.05) rotate('+lean+'deg)';
        setPos(clampX(tx),clampY(ty));
        setTimeout(function(){
          isMoving=false;creature.style.transition='none';
          body.style.transition='transform 0.5s cubic-bezier(0.25,1.5,0.5,1)';
          body.style.transform='rotate(8deg)';
          setTimeout(function(){body.style.transform='rotate(-5deg)';},1500);
          setTimeout(function(){body.style.transform='';},3000);
          if(!bubbleVisible) showBubble('嗯...这段写得不错~',3000);
        },1300);

      }else if(bh==='climb'){
        isMoving=true;
        var bx=W*0.3+Math.random()*W*0.4;
        moveDir=Math.atan2(H-s-physics.y,bx-physics.x);
        creature.style.transition='left 1s cubic-bezier(0.22,1,0.36,1), top 1s cubic-bezier(0.22,1,0.36,1)';
        body.style.transform='scale(0.95,1.06)';
        setPos(clampX(bx),clampY(H-s-10));
        setTimeout(function(){
          var targetY=H*0.3+Math.random()*H*0.3;
          moveDir=Math.atan2(targetY-physics.y,0);
          creature.style.transition='left 4s linear, top 4s cubic-bezier(0.25,0.1,0.25,1)';
          body.style.transform='scale(1.02,0.98) rotate(3deg)';
          setPos(clampX(bx+Math.random()*60-30),clampY(targetY));
          var climbHop=setInterval(function(){
            body.style.transform='scale(1.02,0.96) translateY(-3px) rotate(3deg)';
            setTimeout(function(){body.style.transform='scale(0.98,1.02) rotate(-2deg)';},300);
          },600);
          setTimeout(function(){
            isMoving=false;creature.style.transition='none';clearInterval(climbHop);
            body.style.transition='transform 0.4s cubic-bezier(0.25,1.5,0.5,1)';
            body.style.transform='';physics.rotation=0;
          },4200);
        },1100);

      }else if(bh==='bounce'){
        isMoving=true;
        var cx=W/2-h+Math.random()*80-40, cy=H*0.35+Math.random()*H*0.2;
        moveDir=Math.atan2(cy-physics.y,cx-physics.x);
        body.style.transform='scale(0.8,1.2)';
        setTimeout(function(){
          creature.style.transition='left 0.7s cubic-bezier(0.22,1,0.36,1), top 0.7s cubic-bezier(0.22,1,0.36,1)';
          body.style.transform='scale(1.1,0.9)';
          setPos(clampX(cx),clampY(cy));
          setTimeout(function(){
            isMoving=false;creature.style.transition='none';
            body.style.transform='scale(1.12,0.88)';
            setTimeout(function(){body.style.transform='scale(0.95,1.05)';},100);
            setTimeout(function(){body.style.transform='scale(1.03,0.97)';},200);
            setTimeout(function(){body.style.transform='';},350);
          },750);
        },200);

      }else if(bh==='nap'){
        isMoving=false;
        if(Math.random()<0.5){
          creature.classList.add('daydreaming');
          body.style.transition='transform 0.5s cubic-bezier(0.25,1.5,0.5,1)';
          body.style.transform='rotate('+(Math.random()>0.5?6:-6)+'deg)';
          setTimeout(function(){
            creature.classList.remove('daydreaming');
            body.style.transform='';
          },4000+Math.random()*3000);
        }else{
          doYawn();
        }

      }else if(bh==='shy'){
        isMoving=true;
        var side=Math.random()>0.5;
        var sx=side?8:W-s-8, sy=H*0.3+Math.random()*H*0.4;
        moveDir=Math.atan2(sy-physics.y,sx-physics.x);
        creature.style.transition='left 1.5s cubic-bezier(0.34,1.56,0.64,1), top 1.5s cubic-bezier(0.34,1.56,0.64,1)';
        body.style.transform='scale(0.92,1.06) rotate('+(side?12:-12)+'deg)';
        setPos(clampX(sx),clampY(sy));
        setTimeout(function(){
          isMoving=false;creature.style.transition='none';
          setTimeout(function(){
            body.style.transition='transform 0.4s cubic-bezier(0.25,1.5,0.5,1)';
            var peekRot=side?-8:8;
            body.style.transform='rotate('+peekRot+'deg) translateX('+(side?8:-8)+'px)';
            setTimeout(function(){
              body.style.transform='rotate(0deg)';
              setTimeout(function(){body.style.transform='';},400);
            },2000);
          },500);
        },1600);
      }

      var delay=3000+Math.random()*15000;
      if(bh==='peek') delay=4000+Math.random()*8000;
      if(bh==='nap') delay=5000+Math.random()*10000;
      if(bh==='bounce') delay=6000+Math.random()*12000;
      scheduleWander(delay);
    }

    function scheduleWander(delay){
      clearTimeout(wanderTimer);
      wanderTimer=setTimeout(wander, delay||5000);
    }

    // ===== 15秒无人理 =====
    setInterval(function(){
      if(chatOpen||physics.isFlying||physics.isDragging) return;
      if(Date.now()-lastInteraction>15000){
        creature.style.transition='left 2.5s cubic-bezier(0.34,1.56,0.64,1), top 2.5s cubic-bezier(0.34,1.56,0.64,1)';
        setPos(window.innerWidth/2-getH(),window.innerHeight*0.6);
        setTimeout(function(){ creature.style.transition='none'; doBlink(); }, 2600);
      }
    }, 5000);

    // ===== 气泡系统 =====
    var bubbleVisible=false, bubbleAutoHide=null;
    function showBubble(text,dur){
      clearTimeout(bubbleAutoHide);
      bubbleText.textContent=text;
      var r=creature.getBoundingClientRect();
      var bx=r.left-250; if(bx<10) bx=10;
      var by=r.top-15; if(by<10) by=r.bottom+10;
      bubble.style.left=bx+'px'; bubble.style.top=by+'px';
      bubble.classList.add('show'); bubbleHint.classList.remove('show'); bubbleVisible=true;
      bubbleAutoHide=setTimeout(hideBubble, dur||3500);
    }
    function hideBubble(){
      bubble.classList.remove('show'); bubbleVisible=false;
      var r=creature.getBoundingClientRect();
      bubbleHint.style.left=(r.left-15)+'px'; bubbleHint.style.top=(r.top+getS()+10)+'px';
      bubbleHint.classList.add('show');
    }
    function triggerBounce(){
      creature.classList.remove('bounce'); void creature.offsetWidth;
      creature.classList.add('bounce');
      setTimeout(function(){ creature.classList.remove('bounce'); }, 550);
    }

    // ===== 5秒后打招呼 =====
    setTimeout(function(){
      triggerBounce();
      var greet='';
      if(visitCount===1) greet=cfg.welcomeMessage;
      else if(visitCount===2) greet='又来啦！上次你是'+formatLastTime(visitor.lastVisit)+'来的~ 我记住你了哦！';
      else greet='你是我的老朋友了，来了'+visitCount+'次了~ 有什么好奇的我偷偷告诉你~';
      showBubble(greet, 5000);
    }, 5000);

    // ===== 滚动触发气泡 =====
    var scrollBubbleShown={};
    if(cfg.scrollTriggers && cfg.scrollTriggers.length > 0){
      window.addEventListener('scroll', function(){
        if(chatOpen||bubbleVisible) return;
        var st=window.scrollY+window.innerHeight/2;
        cfg.scrollTriggers.forEach(function(trigger){
          document.querySelectorAll(trigger.selector).forEach(function(sec){
            var sm=sec.getBoundingClientRect().top+window.scrollY+40;
            if(Math.abs(st-sm)<200 && !scrollBubbleShown[trigger.selector]){
              scrollBubbleShown[trigger.selector]=true;
              triggerBounce();
              showBubble(trigger.text,3000);
            }
          });
        });
      });
    }

    // ===== 10秒无交互冒话 =====
    setInterval(function(){
      if(chatOpen||bubbleVisible) return;
      if(Date.now()-lastInteraction>10000&&Math.random()<0.25){
        triggerBounce();
        showBubble(cfg.idleMessages[Math.floor(Math.random()*cfg.idleMessages.length)],3500);
      }
    }, 8000);

    // ===== 点击处理 =====
    function handleCreatureClick(){
      lastInteraction=Date.now();
      if(window.__xiaoma_tracker)window.__xiaoma_tracker.recordClick();
      if(!chatOpen){
        bubble.classList.remove('show'); bubbleHint.classList.remove('show'); bubbleVisible=false;
        var body=document.getElementById('xiaoma-body');
        body.style.transform='scale(0.85, 1.15)';
        setTimeout(function(){ body.style.transform='scale(1.08, 0.93)'; }, 100);
        setTimeout(function(){ body.style.transform=''; }, 250);
        setTimeout(openChat, 300);
      } else {
        closeChat();
      }
    }

    bubbleHint.addEventListener('click', function(){
      if(window.__xiaoma_tracker)window.__xiaoma_tracker.recordBubbleClick();
      bubbleHint.classList.remove('show'); triggerBounce();
      showBubble('点我本体就可以聊天啦~',2500);
    });

    // ===== 聊天窗口 =====
    function openChat(){
      chatOpen=true;
      if(window.__xiaoma_tracker)window.__xiaoma_tracker.recordChatOpen(); creature.classList.add('chatting');
      var r=creature.getBoundingClientRect();
      var wl=r.left-400, wt=r.top-100;
      if(wl<10) wl=r.right+15;
      if(wl+380>window.innerWidth-10) wl=window.innerWidth-395;
      if(wt+540>window.innerHeight-10) wt=window.innerHeight-555;
      if(wt<10) wt=10;
      chatWin.style.left=wl+'px'; chatWin.style.top=wt+'px'; chatWin.style.display='flex';
      if(!greetingLoaded){ greetingLoaded=true; loadGreeting(); }
      chatInput.focus();
    }
    function closeChat(){ chatOpen=false; creature.classList.remove('chatting'); chatWin.style.display='none'; }
    chatClose.addEventListener('click', function(e){ e.stopPropagation(); closeChat(); });

    if(isMobile){
      var chatHeader = chatWin.querySelector("#xiaoma-chat-header");
      var chatDrag = {active:false, startX:0, startY:0, origX:0, origY:0};
      chatHeader.addEventListener("touchstart", function(e){
        chatDrag.active = true;
        chatDrag.startX = e.touches[0].clientX;
        chatDrag.startY = e.touches[0].clientY;
        chatDrag.origX = chatWin.offsetLeft;
        chatDrag.origY = chatWin.offsetTop;
        chatWin.style.transition = "none";
        e.preventDefault();
      });
      chatHeader.addEventListener("touchmove", function(e){
        if(!chatDrag.active) return;
        var dx = e.touches[0].clientX - chatDrag.startX;
        var dy = e.touches[0].clientY - chatDrag.startY;
        chatWin.style.left = (chatDrag.origX + dx) + "px";
        chatWin.style.top = (chatDrag.origY + dy) + "px";
        e.preventDefault();
      });
      chatHeader.addEventListener("touchend", function(){
        chatDrag.active = false;
        chatWin.style.transition = "";
      });
    }
    // ===== 移动端聊天窗口拖拽 =====

    function loadGreeting(){
      var g='';
      if(cfg.greetingText){
        // 使用自定义开场白，支持 {visitCount} 和 {lastVisit} 占位符
        g = cfg.greetingText
          .replace(/\{visitCount\}/g, visitCount)
          .replace(/\{lastVisit\}/g, formatLastTime(visitor.lastVisit));
      } else {
        // 默认开场白
        if(visitCount===1) g='嗨！在看我呢？我是'+cfg.name+cfg.version+' 🐴\n\n我会编程、会聊天、有记忆~ 有什么好奇的尽管问我！';
        else if(visitCount===2) g='又来啦！😊\n\n上次你是'+formatLastTime(visitor.lastVisit)+'来的~ 我记住你了哦！\n\n有什么想聊的？';
        else g='你是我的老朋友了，来了'+visitCount+'次了！😊\n\n我记住你了哦~ 有什么好奇的我偷偷告诉你~';
      }
      var m=document.createElement('div'); m.className='xiaoma-msg bot'; m.textContent=g;
      msgDiv.appendChild(m); msgDiv.scrollTop=msgDiv.scrollHeight;
      if(visitCount>=3){
        setTimeout(function(){
          var tip=document.createElement('div'); tip.className='xiaoma-msg system';
          tip.textContent='💡 '+cfg.name+'可以帮你给主人留言哦~ 试着说"帮我留言"';
          msgDiv.appendChild(tip); msgDiv.scrollTop=msgDiv.scrollHeight;
        },2000);
      }
    }

    // ===== 发送消息 =====
    function sendMessage(){
      var msg=chatInput.value.trim(); if(!msg) return; chatInput.value='';
      var um=document.createElement('div'); um.className='xiaoma-msg user'; um.textContent=msg;
      msgDiv.appendChild(um);
      var tm=document.createElement('div'); tm.className='xiaoma-msg bot typing'; tm.textContent=cfg.name+'正在思考...';
      msgDiv.appendChild(tm); msgDiv.scrollTop=msgDiv.scrollHeight;
      chatSend.disabled=true; chatHistory.push({role:'user',content:msg});
      fetch(cfg.chatApi,{
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({message:msg, history:chatHistory.slice(-10), visit_count:visitCount})
      })
      .then(function(r){return r.json();})
      .then(function(data){
        msgDiv.removeChild(tm);
        var reply=data.reply||'我暂时无法回答，请稍后再试';
        var bm=document.createElement('div'); bm.className='xiaoma-msg bot'; bm.textContent=reply;
        msgDiv.appendChild(bm); chatHistory.push({role:'assistant',content:reply});
        if(window.__xiaoma_tracker)window.__xiaoma_tracker.recordChat(msg,reply);
        msgDiv.scrollTop=msgDiv.scrollHeight; triggerBounce();
        if(data.system_msg){ var sm=document.createElement('div'); sm.className='xiaoma-msg system'; sm.textContent=data.system_msg; msgDiv.appendChild(sm); msgDiv.scrollTop=msgDiv.scrollHeight; }
      })
      .catch(function(){ msgDiv.removeChild(tm); var bm=document.createElement('div'); bm.className='xiaoma-msg bot'; bm.textContent='网络连接出了点问题，请稍后再试 🔄'; msgDiv.appendChild(bm); msgDiv.scrollTop=msgDiv.scrollHeight; })
      .finally(function(){ chatSend.disabled=false; });
    }
    chatSend.addEventListener('click', sendMessage);
    chatInput.addEventListener('keydown', function(e){ if(e.key==='Enter') sendMessage(); });

    // ===== resize =====
    window.addEventListener('resize', function(){
      setPos(clampX(physics.x), clampY(physics.y));
      if(chatOpen){ var r=creature.getBoundingClientRect(); chatWin.style.left=Math.max(10,r.left-400)+'px'; chatWin.style.top=Math.max(10,r.top-100)+'px'; }
    });

    // ===== 启动 =====
    scheduleWander();
    (function eyeLoop(){ updateEyes(); requestAnimationFrame(eyeLoop); })();
  }

  // 暴露到全局
  root.Xiaoma = Xiaoma;

})(typeof window !== 'undefined' ? window : this);
