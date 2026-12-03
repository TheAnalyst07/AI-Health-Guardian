import {
  Component,
  signal
} from '@angular/core';

import { FormsModule } from '@angular/forms';


interface ChatMessage {
  id: number;
  role: 'assistant' | 'user';
  content: string;
  timestamp: Date;
}


interface QuickQuestion {
  label: string;
  question: string;
}


@Component({
  selector: 'app-ai-chatbot',
  standalone: true,
  imports: [FormsModule],
  templateUrl: './ai-chatbot.html',
  styleUrl: './ai-chatbot.scss'
})
export class AiChatbot {

  isOpen = signal(false);
  isTyping = signal(false);

  userMessage = '';

  private messageId = 1;

  messages = signal<ChatMessage[]>([
    {
      id: 1,
      role: 'assistant',
      content:
        'Hello! 👋 I am your AI Health Guardian assistant. ' +
        'I can help you explore insurance policies, hospital bills, ' +
        'claim reviews, and other features of this application.',
      timestamp: new Date()
    }
  ]);

  quickQuestions: QuickQuestion[] = [
    {
      label: '📄 Policy',
      question: 'How can I analyze my insurance policy?'
    },
    {
      label: '🏥 Hospital Bill',
      question: 'How can I analyze my hospital bill?'
    },
    {
      label: '💰 Claim',
      question: 'How can I understand my insurance claim?'
    },
    {
      label: '⚖️ Compare',
      question: 'How can I compare two insurance policies?'
    }
  ];


  // =====================================================
  // OPEN / CLOSE CHAT
  // =====================================================

  toggleChat(): void {
    this.isOpen.update(value => !value);
  }


  closeChat(): void {
    this.isOpen.set(false);
  }


  // =====================================================
  // SEND MESSAGE
  // =====================================================

  sendMessage(): void {

    const text = this.userMessage.trim();

    if (!text || this.isTyping()) {
      return;
    }

    if (text.length > 500) {
      return;
    }

    this.addMessage('user', text);

    this.userMessage = '';

    this.isTyping.set(true);

    setTimeout(() => {

      const response = this.generateResponse(text);

      this.addMessage('assistant', response);

      this.isTyping.set(false);

    }, 650);
  }


  // =====================================================
  // QUICK QUESTIONS
  // =====================================================

  askQuickQuestion(question: string): void {

    if (this.isTyping()) {
      return;
    }

    this.userMessage = question;

    this.sendMessage();
  }


  // =====================================================
  // ADD MESSAGE
  // =====================================================

  private addMessage(
    role: 'assistant' | 'user',
    content: string
  ): void {

    this.messageId++;

    const message: ChatMessage = {
      id: this.messageId,
      role,
      content,
      timestamp: new Date()
    };

    this.messages.update(current => [
      ...current,
      message
    ]);

    setTimeout(() => {
      this.scrollToBottom();
    }, 50);
  }


  // =====================================================
  // RULE-BASED CHATBOT RESPONSES
  // =====================================================

  private generateResponse(question: string): string {

    const text = question.toLowerCase();

    // GREETINGS

    if (
      /\b(hello|hi|hey)\b/.test(text)
    ) {
      return (
        'Hello! 👋 Welcome to AI Health Guardian. ' +
        'You can ask me about policy analysis, hospital bills, ' +
        'claim reviews, claim readiness, appeals, or policy comparison.'
      );
    }


    // POLICY COMPARISON

    if (
      text.includes('compar') ||
      text.includes('difference between policies')
    ) {
      return (
        '⚖️ Insurance Policy Comparison:\n\n' +
        '1. Open the Insurance Policy Comparison section.\n' +
        '2. Upload Policy A and Policy B as PDFs.\n' +
        '3. Click Compare Insurance Policies.\n' +
        '4. Review the differences, matching fields, and source pages.\n\n' +
        'The comparison checks extracted wording. It does not determine which policy is better.'
      );
    }


    // CLAIM APPEAL

    if (
      text.includes('appeal') ||
      text.includes('reconsideration')
    ) {
      return (
        '📝 Claim Appeal Assistant:\n\n' +
        '1. Open the Claim Appeal Assistant.\n' +
        '2. Enter your claim information.\n' +
        '3. Explain the reason for reconsideration.\n' +
        '4. Add disputed deductions and supporting information.\n' +
        '5. Generate your appeal letter.\n' +
        '6. Download the letter as PDF or TXT.\n\n' +
        'Review all details before submitting the letter to your insurer.'
      );
    }


    // CLAIM READINESS

    if (
      text.includes('readiness') ||
      text.includes('documents required') ||
      text.includes('document checklist')
    ) {
      return (
        '📋 Claim Readiness Checker:\n\n' +
        'Select your claim type and mark each document as Uploaded, ' +
        'Missing, or Not Verified.\n\n' +
        'Click Check Claim Readiness to review your preparation status.\n\n' +
        'The checklist is illustrative. Actual requirements depend on your insurer.'
      );
    }


    // HOSPITAL BILL

    if (
      text.includes('hospital bill') ||
      text.includes('billing') ||
      text.includes('duplicate charge')
    ) {
      return (
        '🏥 Hospital Bill Analyzer:\n\n' +
        '1. Upload your hospital bill PDF.\n' +
        '2. Click Analyze Hospital Bill.\n' +
        '3. Review the expense breakdown.\n' +
        '4. Check possible duplicate charges and amount mismatches.\n' +
        '5. Download the analysis report.\n\n' +
        'Any flagged charge should be verified with the hospital.'
      );
    }


    // COMBINED CLAIM REVIEW

    if (
      text.includes('combined') ||
      text.includes('three documents')
    ) {
      return (
        '🔗 Combined Claim Review:\n\n' +
        'Upload your insurance policy, hospital bill, and claim letter.\n\n' +
        'The application compares extracted information across ' +
        'the three documents and highlights items requiring review.\n\n' +
        'You can also download the combined report.'
      );
    }


    // INSURANCE CLAIM

    if (
      text.includes('claim') ||
      text.includes('deduction') ||
      text.includes('rejected')
    ) {
      return (
        '💰 Insurance Claim Analyzer:\n\n' +
        '1. Upload your claim settlement or rejection letter.\n' +
        '2. Click Analyze My Claim.\n' +
        '3. Review the claimed, approved, and deducted amounts.\n' +
        '4. Check the deduction breakdown and clarification questions.\n\n' +
        'The analyzer does not determine whether the insurer’s decision is correct.'
      );
    }


    // POLICY ANALYSIS

    if (
      text.includes('policy') ||
      text.includes('insurance') ||
      text.includes('waiting period') ||
      text.includes('coverage') ||
      text.includes('exclusion')
    ) {
      return (
        '📄 Insurance Policy Analyzer:\n\n' +
        '1. Upload your health insurance policy PDF.\n' +
        '2. Click Analyze My Policy.\n' +
        '3. Review extracted conditions, waiting periods, and exclusions.\n' +
        '4. Use Ask Health Guardian to retrieve relevant passages from the policy.\n\n' +
        'Always verify extracted information against the original document.'
      );
    }


    // DEFAULT RESPONSE

    return (
      'I can help you navigate AI Health Guardian and explain its features.\n\n' +
      'Try asking about:\n' +
      '• Insurance Policy Analyzer\n' +
      '• Hospital Bill Analyzer\n' +
      '• Insurance Claim Analyzer\n' +
      '• Combined Claim Review\n' +
      '• Claim Readiness Checker\n' +
      '• Claim Appeal Assistant\n' +
      '• Insurance Policy Comparison\n\n' +
      'I currently use predefined responses. Document-specific AI conversations ' +
      'will be added when we integrate Ollama.'
    );
  }


  // =====================================================
  // SCROLL TO LATEST MESSAGE
  // =====================================================

  private scrollToBottom(): void {

    const container = document.getElementById(
      'ai-chat-messages'
    );

    if (container) {
      container.scrollTop = container.scrollHeight;
    }
  }


  // =====================================================
  // CLEAR CHAT
  // =====================================================

  clearChat(): void {

    if (this.isTyping()) {
      return;
    }

    this.messageId++;

    this.messages.set([
      {
        id: this.messageId,
        role: 'assistant',
        content:
          'Chat cleared! 👋 How can I help you with AI Health Guardian?',
        timestamp: new Date()
      }
    ]);
  }
}