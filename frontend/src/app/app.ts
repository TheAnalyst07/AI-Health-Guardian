import {
  Component
} from '@angular/core';

import {
  RouterOutlet
} from '@angular/router';

import {
  AiChatbot
} from './ai-chatbot/ai-chatbot';


@Component({
  selector: 'app-root',
  standalone: true,
  imports: [
    RouterOutlet,
    AiChatbot
  ],
  templateUrl: './app.html',
  styleUrl: './app.scss'
})
export class App {

}