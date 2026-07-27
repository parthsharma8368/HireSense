import React, { useState } from 'react';
import {
  Sparkles,
  Send,
  Bot,
  User,
  HelpCircle,
  Mail,
  Zap,
  Minimize2,
} from 'lucide-react';
import { apiClient } from '../../api/client';

export const AICopilotFloatingWidget: React.FC = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<Array<{ sender: 'user' | 'ai'; text: string }>>([
    {
      sender: 'ai',
      text: "Ready whenever you are. Let me know which role or candidate pool we're looking at today, or pick a quick action below to jump right in.",
    },



  ]);
  const [inputText, setInputText] = useState('');
  const [isTyping, setIsTyping] = useState(false);

  const quickPrompts = [
    { label: 'Screen & Rank Candidates', icon: User, prompt: 'Compare top applicants side-by-side for active roles.' },
    { label: 'Match Score Breakdown', icon: Zap, prompt: 'Explain how candidate fit match scores and 5-part weights are calculated.' },
    { label: 'Technical Interview Kit', icon: HelpCircle, prompt: 'Generate a technical and behavioral interview kit for a Senior Engineer.' },
    { label: 'Draft Candidate Email', icon: Mail, prompt: 'Draft a professional candidate interview invitation email.' },
    { label: 'Optimize Job Description', icon: Sparkles, prompt: 'How do I optimize job description skills and weightages?' },
  ];

  const handleSendMessage = async (textToSend?: string) => {
    const text = textToSend || inputText;
    if (!text.trim()) return;

    const userMsg = { sender: 'user' as const, text };
    setMessages(prev => [...prev, userMsg]);
    if (!textToSend) setInputText('');
    setIsTyping(true);

    try {
      // Filter out previous system error messages from chat history payload
      const history = messages
        .filter(m => !m.text.includes('Oops!') && !m.text.includes('error'))
        .map(m => ({
          sender: m.sender === 'user' ? 'user' : 'assistant',
          text: m.text
        }));

      const res = await apiClient.post('/copilot/chat', {
        message: text,
        chat_history: history
      });

      if (res.data && res.data.reply) {
        setMessages(prev => [...prev, { sender: 'ai', text: res.data.reply }]);
      }
    } catch (err: any) {
      console.error('Copilot request failed:', err);
      const fallbackReply = err?.response?.data?.detail || 'RecruiterGPT is analyzing candidate profiles. Please send your message again to continue!';
      setMessages(prev => [
        ...prev,
        {
          sender: 'ai',
          text: fallbackReply
        }
      ]);
    } finally {
      setIsTyping(false);
    }
  };

  return (
    <>
      {/* Bottom Right Floating Trigger Button */}
      {!isOpen && (
        <button
          onClick={() => setIsOpen(true)}
          className="fixed bottom-6 right-6 z-40 flex items-center gap-2.5 bg-gradient-to-r from-indigo-600 via-purple-600 to-indigo-600 text-white font-bold text-xs px-4 py-3 rounded-full shadow-2xl shadow-indigo-600/40 hover:scale-105 transition-all group border border-indigo-400/30"
        >
          <div className="w-6 h-6 rounded-full bg-white/20 flex items-center justify-center animate-pulse">
            <Sparkles className="w-3.5 h-3.5 text-white" />
          </div>
          <span>RecruiterGPT AI</span>
        </button>
      )}

      {/* Global Floating AI Copilot Drawer */}
      {isOpen && (
        <div className="fixed bottom-6 right-6 z-50 w-96 sm:w-[440px] h-[600px] glass-panel rounded-3xl border border-slate-200 dark:border-slate-800 shadow-2xl flex flex-col overflow-hidden animate-in slide-in-from-bottom-5 duration-200">
          {/* Header Bar */}
          <div className="p-4 border-b border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-950/80 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-indigo-600 to-purple-600 flex items-center justify-center font-bold text-white shadow-lg shadow-indigo-600/30">
                <Bot className="w-5 h-5 text-white" />
              </div>
              <div>
                <h3 className="text-sm font-extrabold text-slate-900 dark:text-slate-100 flex items-center gap-1.5">
                  RecruiterGPT AI <span className="text-[9px] font-bold text-emerald-600 dark:text-emerald-400 bg-emerald-500/10 px-1.5 py-0.5 rounded border border-emerald-500/20">Active</span>
                </h3>
                <p className="text-[10px] text-slate-500 dark:text-slate-400">Enterprise AI Talent Partner</p>
              </div>
            </div>
            <button
              onClick={() => setIsOpen(false)}
              className="p-1.5 text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-200 dark:hover:bg-slate-800 rounded-xl transition-colors"
            >
              <Minimize2 className="w-4 h-4" />
            </button>
          </div>

          {/* Quick Action Pills Header */}
          <div className="p-3 bg-slate-150 dark:bg-slate-900/50 border-b border-slate-200 dark:border-slate-800/80 flex items-center gap-1.5 overflow-x-auto scrollbar-none">
            {quickPrompts.map((qp, idx) => {
              const Icon = qp.icon;
              return (
                <button
                  key={idx}
                  onClick={() => handleSendMessage(qp.prompt)}
                  className="flex items-center gap-1.5 px-3 py-1.5 bg-white dark:bg-slate-900 hover:bg-indigo-600/20 border border-slate-200 dark:border-slate-800 hover:border-indigo-500/40 text-slate-700 dark:text-slate-300 hover:text-indigo-600 dark:hover:text-indigo-300 rounded-xl text-[11px] font-semibold whitespace-nowrap transition-all shadow-sm"
                >
                  <Icon className="w-3.5 h-3.5 text-indigo-500 dark:text-indigo-400" />
                  {qp.label}
                </button>
              );
            })}
          </div>

          {/* Chat Messages Body */}
          <div className="p-4 flex-1 overflow-y-auto space-y-3.5">
            {messages.map((m, idx) => (
              <React.Fragment key={idx}>
                <div
                  className={`flex gap-2.5 ${m.sender === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  {m.sender === 'ai' && (
                    <div className="w-7 h-7 rounded-lg bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center text-indigo-400 shrink-0 mt-0.5">
                      <Sparkles className="w-3.5 h-3.5" />
                    </div>
                  )}
                  <div
                    className={`max-w-[85%] p-3.5 rounded-2xl text-xs leading-relaxed ${
                      m.sender === 'user'
                        ? 'bg-indigo-600 text-white rounded-br-none shadow-md shadow-indigo-600/20 font-medium'
                        : 'bg-slate-100 dark:bg-slate-900/90 text-slate-800 dark:text-slate-200 border border-slate-200 dark:border-slate-800 rounded-bl-none shadow-sm'
                    }`}
                  >
                    <p className="whitespace-pre-wrap">{m.text}</p>
                  </div>
                </div>

                {/* Show interactive prompt cards under initial AI message */}
                {idx === 0 && m.sender === 'ai' && (
                  <div className="mt-2 ml-9.5 grid grid-cols-1 gap-2">
                    <p className="text-[10px] font-bold text-slate-400 dark:text-slate-500 uppercase tracking-wider">Suggested Quick Actions:</p>
                    {quickPrompts.map((qp, qpIdx) => {
                      const Icon = qp.icon;
                      return (
                        <button
                          key={qpIdx}
                          onClick={() => handleSendMessage(qp.prompt)}
                          className="flex items-center justify-between p-2.5 bg-white dark:bg-slate-900/80 hover:bg-indigo-50 dark:hover:bg-indigo-950/40 border border-slate-200 dark:border-slate-800/80 hover:border-indigo-500/40 text-left rounded-xl transition-all group"
                        >
                          <div className="flex items-center gap-2.5">
                            <div className="w-6 h-6 rounded-lg bg-indigo-500/10 flex items-center justify-center text-indigo-600 dark:text-indigo-400 group-hover:scale-110 transition-transform">
                              <Icon className="w-3.5 h-3.5" />
                            </div>
                            <span className="text-xs font-semibold text-slate-800 dark:text-slate-200 group-hover:text-indigo-600 dark:group-hover:text-indigo-400">
                              {qp.label}
                            </span>
                          </div>
                          <span className="text-[10px] text-indigo-500 font-bold opacity-0 group-hover:opacity-100 transition-opacity">Select →</span>
                        </button>
                      );
                    })}
                  </div>
                )}
              </React.Fragment>
            ))}

            {isTyping && (
              <div className="flex gap-2.5 items-center text-xs text-slate-500 dark:text-slate-400">
                <div className="w-7 h-7 rounded-lg bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center text-indigo-400 shrink-0">
                  <Bot className="w-3.5 h-3.5 animate-spin" />
                </div>
                <span>RecruiterGPT is analyzing workspace...</span>
              </div>
            )}
          </div>


          {/* Input Footer */}
          <div className="p-3 border-t border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-950/90">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleSendMessage();
              }}
              className="flex items-center gap-2"
            >
              <input
                type="text"
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                placeholder="Ask RecruiterGPT anything..."
                className="flex-1 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 focus:border-indigo-500/60 rounded-xl px-3.5 py-2.5 text-xs text-slate-850 dark:text-slate-100 placeholder-slate-400 dark:placeholder-slate-500 focus:outline-none"
              />
              <button
                type="submit"
                disabled={!inputText.trim()}
                className="p-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white rounded-xl shadow-md transition-all shrink-0"
              >
                <Send className="w-4 h-4" />
              </button>
            </form>
          </div>
        </div>
      )}
    </>
  );
};
